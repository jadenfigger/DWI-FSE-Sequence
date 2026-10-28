"""Protocol-derived primary-pathway b matrices; model output, not calibration.

Logical axes are x=read, y=phase, z=slice, as in the nominal .bvec. The
instantaneous-RF convention and ss-MGOT branch selection match FINAL_REPORT §8.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
import sys
import tempfile

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
AXES = "logical x=read, y=phase, z=slice; s/mm^2; columns bxx byy bzz bxy bxz byz"
MODEL_REVISION = "v184-primary-pwc-rf3us-gradient-rfdelay-v4-acquired-nav2-perrow-rfprovenance"


def components(matrix):
    b = np.asarray(matrix)
    return b[..., (0, 1, 2, 0, 0, 1), (0, 1, 2, 1, 2, 2)]


def resolve_ppl(protocol):
    m = re.search(r"^:PPL\s+([^\r\n]+)", protocol, re.M)
    if not m:
        raise ValueError("embedded :PPL is missing")
    name = m[1].strip().strip('"').replace("\\", "/").rsplit("/", 1)[-1]
    version = re.search(r"-([\d.]+)(?:_newrf)?\.ppl$", name, re.I)
    if not version or version[1] not in ("1.8", "1.81", "1.82", "1.83", "1.84", "1.91", "1.911", "1.912"):
        raise ValueError(f"unsupported sequence {name}")
    # Console v1.91 scans used the method-only v7 snapshot, whereas scanner/1.91
    # currently holds a different combined source. Resolve to the acquired lineage.
    folder = ROOT / ("docs/v181_v1911/baseline_v7" if version[1] == "1.91" else "scanner")
    paths = [p for p in folder.glob("*.ppl") if p.name.lower() == name.lower()]
    if len(paths) != 1:
        raise FileNotFoundError(f"repo PPL not found for {name}")
    return paths[0], version[1]


def ppl_version(protocol):
    """Sequence version from the embedded :PPL name; needs no repository files."""
    m = re.search(r"^:PPL\s+([^\r\n]+)", protocol, re.M)
    if not m:
        return None
    name = m[1].strip().strip('"').replace("\\", "/").rsplit("/", 1)[-1]
    version = re.search(r"-([\d.]+)(?:_newrf)?\.ppl$", name, re.I)
    return version[1] if version else None


def navigator_policy(protocol, nav_mode="auto", shot_mode="auto"):
    """Resolve automatic navigator defaults without overriding explicit choices.

    Uses the PPL name only, so the defaults hold when scanner/recon is copied
    out of the repository.
    """
    version = ppl_version(protocol)
    # v1.84: per-echo navigator phase only (the 20 October in-vivo off-centre
    # fix); amplitude deramp stays off. nav_on 2 shot phases are measured.
    defaults = ("phase", "constant+linear") if version == "1.84" else ("deramp", "constant+linear")
    nav = defaults[0] if nav_mode == "auto" else nav_mode
    shot = defaults[1] if shot_mode == "auto" else shot_mode
    return nav, shot


def _integrate(led, t0, t1, flips, frozen, lag):
    from dwfse.btensor import integrate_interval
    events = [(t, "flip") for t in flips if t0 < t < t1]
    events += [(a, "freeze") for a, _ in frozen if t0 < a < t1]
    events += [(b, "thaw") for _, b in frozen if t0 < b < t1]
    events.sort()
    marks = [t0] + [e[0] for e in events] + [t1]
    kinds = [None] + [e[1] for e in events]
    q, B, held = np.zeros(3), np.zeros((3, 3)), False
    fac = led["H"] * 1e3 / 32767
    for index, (a, b) in enumerate(zip(marks[:-1], marks[1:])):
        if kinds[index] == "flip":
            q = -q
        elif kinds[index] == "freeze":
            held = True
        elif kinds[index] == "thaw":
            held = False
        cuts = {a, b}
        for axis in "SPR":
            times = led["G"][axis].t + lag
            cuts.update(times[(times > a) & (times < b)].tolist())
        cuts = sorted(cuts)
        for start, end in zip(cuts[:-1], cuts[1:]):
            if end <= start:
                continue
            g = np.zeros(3) if held else np.array([
                led["G"][axis].value_at((start + end) / 2 - lag) for axis in "SPR"
            ]) * fac
            q, delta = integrate_interval(q, g, g, (end - start) * 1e-6)
            B += delta
    return q, B


def diffusion_row_overrides(diff, row, count, *, big_delta=True, small_delta=True):
    """Mapper overrides for one diffusion row, repeated over active rows."""
    result = {}
    if big_delta and "big_deltas_us" in diff:
        result["acq_deltas"] = [int(round(diff["big_deltas_us"][row]))] * count
    if small_delta and "small_deltas_us" in diff:
        result["acq_small_deltas"] = [int(round(diff["small_deltas_us"][row]))] * count
    return result


def nominal_b_from_dac(protocol, diff):
    """Stejskal-Tanner nominal b for DAC-mode steps, using row timing."""
    d = np.asarray(diff.get("small_deltas", np.full(diff["n"], diff["delta"]))) * .001
    D = np.asarray(diff.get("big_deltas", np.full(diff["n"], diff["big_delta"]))) * .001
    h = re.search(r":GRADIENT_STRENGTH\s+\w+,\s*\d+,\s*(-?\d+)", protocol)
    if not h:
        return np.zeros(diff["n"])
    return 39.69 * d*d*(D-d/3) * (diff["dac"] / 32767 * float(h[1]) * 1000)**2


def _model(ppl, protocol, diff, imaging_views, echo):
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    from dwfse.ppl.run import map_events
    from dwfse.ppl.ledger import build_ledger, adc_middle_times
    from dwfse.ppl.ppr import read_ppr
    count = diff["n"]
    matrices, branches, shot_indices = [], [], []
    representative_rf = None
    # The mapper accepts a PPR file. Only this temporary copy is created; the
    # adjacent PPR and raw scan are never used or modified.
    with tempfile.TemporaryDirectory(prefix="dwfse_beff_") as directory:
        ppr = Path(directory) / "embedded.ppr"
        ppr.write_text(protocol, encoding="latin-1")
        acquired, _ = read_ppr(ppr)
        has_big_delta_array = re.search(r"^:VAR_ARRAY\s+acq_deltas,", protocol, re.M | re.I) is not None
        has_small_delta_array = re.search(r"^:VAR_ARRAY\s+acq_small_deltas,", protocol, re.M | re.I) is not None
        mode2 = acquired.get("nav_on", 0) == 2
        # One leading volume train per slice/block precedes imaging. Preserve
        # actual mode-2 waveforms, including its mirrored phase rewinder. Averages
        # occur outside this group; their absolute RF phase does not alter B.
        batch = acquired.get("batch_slices", 0) or acquired.get("no_slices", 1)
        leading_shots = batch * acquired.get("view_block", 1) * acquired.get("no_views_2", 1)
        max_shots = leading_shots + 1 if mode2 else 1
        for row in range(count):
            overrides = dict(no_disacq=0)
            if not mode2:
                overrides.update(nav_on=0, no_views=imaging_views)
            for axis in "xyz":
                m = re.search(rf":VAR_ARRAY\s+acq_{axis},\s*\d+,(.*?)(?=\r?\n:|\Z)", protocol, re.S | re.I)
                vals = [float(v) for v in re.findall(r"-?[\d.]+", m[1])]
                overrides[f"acq_{axis}"] = [int(vals[row])] * count
            key = "acq_b" if diff["b"] is not None else "acq_grad"
            # DAC mode scale remains in the protocol; do not apply it twice.
            m = re.search(rf":VAR_ARRAY\s+{key},\s*\d+,(.*?)(?=\r?\n:|\Z)", protocol, re.S | re.I)
            vals = [float(v) for v in re.findall(r"-?[\d.]+", m[1])]
            overrides[key] = [int(vals[row])] * count
            # Timing arrays are in microseconds in the PPR. Select the
            # diffusion row being modelled, then repeat it across the mapper's
            # active acquisition rows so each cached matrix uses its own Δ/δ.
            overrides.update(diffusion_row_overrides(
                diff, row, count,
                big_delta=has_big_delta_array,
                small_delta=has_small_delta_array,
            ))
            it = map_events(ppl, ppr, overrides=overrides, max_shots=max_shots,
                            rf_latency_us=3., stmt_cost_us=0., expr_costs=True, expr_scale=.8)
            if it.vars.get("v19_error_code") and it.vars["v19_error_code"].value:
                raise ValueError(f"event model rejected protocol: E{it.vars['v19_error_code'].value}")
            hazards = [f for f in it.flags if f["kind"] == "timer_overrun"
                       or (f["kind"] == "gradient" and "ignored" in f.get("message", f.get("msg", "")))]
            if hazards:
                raise ValueError(f"event model has timing/gradient hazards: {hazards[0]}")
            shot_index = 1
            if mode2:
                first_imaging = next((a for a in it.adc if a.get("vars", {}).get("nav_cnt") == 1), None)
                if first_imaging is None:
                    raise ValueError("event model produced no mode-2 imaging shot")
                starts = [e[1] for e in it.misc_events if e[0] == "shot"]
                shot_index = int(np.searchsorted(starts, first_imaging["t_init"], side="right"))
            led = build_ledger(it, shot_index)
            # The optional CHESS Gaussian is a saturation pulse, not the
            # imaging excitation. Including it here shifts the excitation and
            # refocusing indices and corrupts the primary-pathway model.
            chess_gauss = ("chess_rfnum" in ppl.read_text(encoding="latin-1")
                           and re.search(r"^:VAR\s+chess_on,\s*1\b", protocol, re.M | re.I)
                           and re.search(r"^:VAR\s+chess_gauss,\s*[1-9]\d*\b", protocol, re.M | re.I))
            rf = [p for p in led["rf"] if not (chess_gauss and p.get("frame", "").lower() == "gauss")]
            if representative_rf is None:
                representative_rf = rf
            adcs = adc_middle_times(it, led)
            if len(adcs) < echo or not rf:
                raise ValueError("event model produced no requested imaging echo")
            lag = float(it.vars["rfdelay"].value)
            method = any(p["frame"] == "v19_slrtip90" for p in rf)
            frozen = []
            if method:
                flips = [p["t_center"] for p in rf if "180" in p["frame"]]
                tip = next(p["t_center"] for p in rf if p["frame"] == "v19_slrtip90")
                reexc = next(p["t_center"] for p in rf if p["frame"] == "v19_reexc90")
                frozen = [(tip, reexc)]
                candidates = {"carrier": flips, "conjugate": sorted(flips + [reexc])}
            else:
                candidates = {"primary": [p["t_center"] for p in rf[1:]]}
            results = {name: _integrate(led, rf[0]["t_center"], adcs[echo - 1][1], times, frozen, lag)
                       for name, times in candidates.items()}
            branch = min(results, key=lambda name: np.linalg.norm(results[name][0]))
            b = results[branch][1]
            matrices.append(b[np.ix_([2, 1, 0], [2, 1, 0])])
            branches.append(branch)
            shot_indices.append(shot_index)
    return dict(matrices=np.asarray(matrices).tolist(), branches=branches,
                shot_indices=shot_indices,
                RFEvents=_rf_event_metadata(representative_rf or []))


def _rf_event_metadata(events):
    """Describe played RF events without claiming a measured flip angle.

    The v1.84 RF pair has distinct excitation and refocuser frames.  Its
    nominal flip targets are metadata only; the source-model b tensor still
    uses ideal instantaneous flips and the event multiplier is not a B1
    calibration.
    """
    output = []
    for event in events:
        frame = str(event.get("frame", ""))
        lower = frame.lower()
        if lower == "v184_exc90":
            role, target = "excitation", 90
        elif lower == "v184_ref180":
            role, target = "refocusing", 180
        else:
            role, target = "unspecified", None
        amp = np.asarray(event.get("amp", []), dtype=float)
        dwell = float(event.get("dt", 0.0))
        samples = np.asarray(event.get("samples", []), dtype=float)
        duration = float(len(samples) * dwell)
        # The paired v1.84 frames have exactly two zero guard records around
        # the 666-record active pulse. `gated_samples` measures RF-on state
        # transitions, which can include a boundary record and is not the
        # pulse-library active-sample count.
        guards = 2 if lower in ("v184_exc90", "v184_ref180") and len(samples) >= 2 else 0
        active_samples = len(samples) - guards if guards else int(event.get("gated_samples", 0))
        output.append({
            "Role": role,
            "NominalFlipTargetDeg": target,
            "Frame": frame,
            "Library": event.get("library"),
            "Multiplier": float(event.get("mul", 0.0)),
            "StartTimeUs": float(event.get("t_go", 0.0)),
            "CenterTimeUs": float(event.get("t_center", 0.0)),
            "DurationUs": duration,
            "ActiveSampleCount": int(active_samples),
            "ZeroGuardSampleCount": int(guards),
            "ActiveDurationUs": float(active_samples * dwell),
            "TransmitGateDurationUs": float(event.get("gated_samples", 0) * dwell),
            "DwellUs": dwell,
            "PeakAbsNormalizedAmplitude": float(np.max(np.abs(amp))) if amp.size else 0.0,
            "SignedNormalizedAreaUs": float(np.sum(amp) * dwell) if amp.size else 0.0,
            "NormalizedEnergyUs": float(np.sum(amp * amp) * dwell) if amp.size else 0.0,
            "FlipAngleCalibration": "nominal target only; scanner B1/rfcal not independently measured",
        })
    return output


def _rf_library_provenance(ppl):
    """Hash every declared RF1 library when its source file is local."""
    declarations = re.findall(
        r'^#use\s+RF1\s+"([^"\r\n]+)"\s+(\w+)\b',
        ppl.read_text(encoding="latin-1"), re.M | re.I)
    libraries = []
    for declared, alias in declarations:
        basename = declared.replace("\\", "/").rsplit("/", 1)[-1]
        candidates = [ROOT / "scanner/rf" / basename,
                      ROOT / "scanner/utilities" / basename]
        library = next((p for p in candidates if p.is_file()), None)
        libraries.append({
            "Alias": alias,
            "Declared": declared,
            "Path": str(library) if library else None,
            "SHA256": hashlib.sha256(library.read_bytes()).hexdigest() if library else None,
        })
    primary = next((item for item in libraries if item["Alias"].lower() == "pf1"), None)
    result = {"Declared": primary["Declared"] if primary else None,
              "Path": primary["Path"] if primary else None,
              "SHA256": primary["SHA256"] if primary else None,
              "Libraries": libraries}
    return result


def effective_b(protocol, diff, no_volumes, imaging_views, pe_order=1,
                cache_dir=None, calibration_path=None):
    """Never raise on modelling/calibration failure: retain a nominal fallback."""
    warnings = ["Source model only: instantaneous RF primary pathway, assumed RF latency 3 us, "
                "gradient delay=rfdelay; mixed FSE pathways and measured gradient calibration are not modelled."]
    step = np.arange(no_volumes) % max(diff["n"], 1)
    # ETL comes from embedded protocol for linear/reverse-centric centre echo.
    m = re.search(r":VIEWS_PER_SEGMENT\s+\w+,\s*(\d+)", protocol)
    etl = int(m[1]) if m else 8
    if re.search(r"^:VAR\s+nav_on,\s*2\b", protocol, re.M):
        etl -= 1   # mode 2 stores VIEWS_PER_SEGMENT = ETL+1
    echo = 1 if pe_order == 1 else (etl if pe_order == 6 else etl // 2 + 1)
    nominal = diff["b"]
    if nominal is None:
        # Same nominal diffusion-lobe kernel as PPL (grad_var is Hz/mm).
        nominal = nominal_b_from_dac(protocol, diff)
    nominal_matrices = nominal[:, None, None] * diff["unit"][:, :, None] * diff["unit"][:, None, :]
    matrices = nominal_matrices.copy()
    source, applied, details = "nominal-fallback", False, {}
    try:
        ppl, version = resolve_ppl(protocol)
        rf_library = _rf_library_provenance(ppl)
        hashes = dict(PPL=hashlib.sha256(ppl.read_bytes()).hexdigest(),
                      Protocol=hashlib.sha256(protocol.encode("latin-1")).hexdigest(),
                      RF1={item["Alias"]: item["SHA256"] for item in rf_library["Libraries"]})
        key = hashlib.sha256(json.dumps([MODEL_REVISION, hashes, echo], sort_keys=True).encode()).hexdigest()
        details["CacheKey"] = key
        cache = Path(cache_dir) / (key + ".json") if cache_dir else None
        if cache and cache.exists():
            model = json.loads(cache.read_text())
            details["CacheHit"] = True
        else:
            model = _model(ppl, protocol, diff, imaging_views, echo)
            details["CacheHit"] = False
            if cache:
                cache.parent.mkdir(parents=True, exist_ok=True)
                cache.write_text(json.dumps(model), encoding="utf-8")
        candidate = np.asarray(model["matrices"], dtype=float)
        if candidate.shape != (diff["n"], 3, 3) or not np.all(np.isfinite(candidate)) or not np.allclose(candidate, candidate.transpose(0, 2, 1)):
            raise ValueError("invalid cached/modelled b-matrix table")
        matrices = candidate
        source = "event-model-primary-pathway"
        details.update(Hashes=hashes, PPL=str(ppl), RF1Library=rf_library,
                       RFEvents=model.get("RFEvents", []),
                       Branches=model["branches"], ModelRevision=MODEL_REVISION,
                       RepresentativeImagingShotIndex=model.get("shot_indices", []))
        if calibration_path and Path(calibration_path).exists():
            try:
                config = json.loads(Path(calibration_path).read_text())
                calibration = config.get("versions", {}).get(version)
                if calibration is not None:
                    scale = np.asarray(calibration.get("axis_scale", [1, 1, 1]), float)
                    additive = np.asarray(calibration.get("additive_bmatrix", np.zeros((3, 3))), float)
                    if scale.shape != (3,) or additive.shape != (3, 3) or not np.all(np.isfinite(scale)) or not np.all(np.isfinite(additive)) or np.any(scale <= 0) or not np.allclose(additive, additive.T):
                        raise ValueError("axis_scale must be 3 positive gradient factors; additive_bmatrix must be a finite symmetric 3x3 matrix")
                    calibrated = matrices * scale[None, :, None] * scale[None, None, :] + additive
                    if np.min(np.linalg.eigvalsh(calibrated)) < -1e-6:
                        raise ValueError("calibration produces a non-positive b matrix")
                    matrices, applied = calibrated, True
                    source += "+calibration"
                    details["Calibration"] = calibration
                    details["CalibrationSHA256"] = hashlib.sha256(Path(calibration_path).read_bytes()).hexdigest()
            except Exception as exc:
                warnings.append(f"Calibration ignored: {type(exc).__name__}: {exc}")
    except Exception as exc:
        matrices, source, applied = nominal_matrices.copy(), "nominal-fallback", False
        warnings.append(f"Effective-b model unavailable; nominal fallback: {type(exc).__name__}: {exc}")
    warnings.append("BMatrixEcho is the echo containing the k-space centre (centric: 1; "
                    "reverse-centric: ETL; linear: ETL/2+1), represented by the first imaging shot; "
                    "shot-dependent phase-encode b terms are not a volume average.")
    volumes = matrices[step]
    return dict(EffectiveBValue=np.trace(volumes, axis1=1, axis2=2).tolist(),
                BMatrix=components(volumes).tolist(), BMatrixEcho=echo,
                BMatrixSource=source, BMatrixWarnings=warnings, BMatrixAxes=AXES,
                BMatrixCalibrationApplied=applied, BMatrixModel=details)


def write_b_sidecars(stem, metadata):
    Path(str(stem) + "_beff.bval").write_text(" ".join(f"{b:.8g}" for b in metadata["EffectiveBValue"]) + "\n")
    np.savetxt(str(stem) + "_bmatrix.txt", metadata["BMatrix"], fmt="%.9g", header=AXES)
