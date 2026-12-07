"""Package v1.84 source, paired RF assets, protocol variants, and evidence."""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
import xml.etree.ElementTree as ET
import zipfile

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs/v184"
REJECTED_DESIGN = DOC / "pair_research/rejected_stock_seed/rf_pair_design.npz"
NEIGHBOR_DEPLETION_LIMIT = 0.01


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_json(path: Path) -> dict:
    if not path.is_file():
        raise FileNotFoundError(f"Required final validation artifact is missing: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def validate_final_evidence() -> dict:
    """Reject stale or failed evidence before producing a release package."""
    design_npz = DOC / "rf_pair_design.npz"
    design_hash = _sha256(design_npz)
    if REJECTED_DESIGN.is_file() and _sha256(REJECTED_DESIGN) == design_hash:
        raise RuntimeError("Current RF pair is the explicitly rejected ba68 stock-seed design")

    exc_path = ROOT / "scanner/rf/v184_exc90.seq"
    ref_path = ROOT / "scanner/rf/v184_ref180.seq"
    ppl_path = ROOT / "scanner/FSE_dwi_CPMG_non_CPMG_twoTE-1.84_newrf.ppl"
    ppr_path = ROOT / "scanner/FSE_dwi_CPMG_non_CPMG_twoTE-1.84_newrf.ppr"
    asset_hashes = {exc_path.relative_to(ROOT).as_posix(): _sha256(exc_path),
                    ref_path.relative_to(ROOT).as_posix(): _sha256(ref_path)}
    ppl_hash, ppr_hash = _sha256(ppl_path), _sha256(ppr_path)

    library = _load_json(DOC / "rf_pair_library_manifest.json")
    contract = library.get("design_contract", {})
    if contract.get("sha256") != design_hash:
        raise RuntimeError("RF library manifest was built from a different design NPZ")
    for role, path in (("v184_exc90", exc_path), ("v184_ref180", ref_path)):
        record = library.get("pulses", {}).get(role, {})
        if record.get("sha256") != _sha256(path):
            raise RuntimeError(f"RF library manifest hash does not match current asset: {path}")

    profiles = _load_json(DOC / "rf_pair_profiles.json")
    if profiles.get("inputs", {}).get("pair_npz_sha256") != design_hash:
        raise RuntimeError("RF profile report does not match the current design NPZ")

    sensitivity = _load_json(DOC / "rf_pair_sensitivity.json")
    inputs = sensitivity.get("inputs", {})
    if inputs.get("pair_npz_sha256") != design_hash:
        raise RuntimeError("Sensitivity report does not match the current RF design NPZ")
    stock_ppl_path = ROOT / "scanner/FSE_dwi_CPMG_non_CPMG_twoTE-1.84.ppl"
    stock_ppr_path = ROOT / "scanner/FSE_dwi_CPMG_non_CPMG_twoTE-1.84.ppr"
    if (inputs.get("ppl_sha256") != _sha256(stock_ppl_path) or
            inputs.get("ppr_sha256") != _sha256(stock_ppr_path)):
        raise RuntimeError("Sensitivity report was produced from different stock PPL/PPR event schedules")
    checked_bands = 0
    max_neighbor_extra = 0.0
    for case in sensitivity.get("isolated_neighbor_mz_proxy", {}).get("conditions", []):
        bands = case.get("bands", {})
        neighbors = [band for name, band in bands.items() if name != "center_+0.0_mm"]
        if len(neighbors) != 2:
            raise RuntimeError("Sensitivity report is missing one of the two neighbor bands")
        for band in neighbors:
            stock = band.get("stock_mean_one_minus_mz")
            pair = band.get("pair_mean_one_minus_mz")
            if (not isinstance(stock, (int, float)) or not isinstance(pair, (int, float)) or
                    not math.isfinite(float(stock)) or not math.isfinite(float(pair))):
                raise RuntimeError("Neighbor Mz report has a missing or invalid depletion value")
            extra = max(float(pair) - float(stock), 0.0)
            max_neighbor_extra = max(max_neighbor_extra, extra)
            checked_bands += 1
    if not checked_bands:
        raise RuntimeError("Sensitivity report contains no neighbor-band checks")
    if max_neighbor_extra > NEIGHBOR_DEPLETION_LIMIT:
        raise RuntimeError(
            f"Neighbor-band extra depletion {max_neighbor_extra:.6g} exceeds "
            f"the {NEIGHBOR_DEPLETION_LIMIT:g} release limit"
        )

    direct_neighbor = _load_json(DOC / "rf_pair_neighbor_eventbloch_verification.json")
    direct_hashes = direct_neighbor.get("input_hashes", {})
    expected_direct_hashes = {
        "candidate_pair_npz": design_hash,
        "stock_rf_library": _sha256(ROOT / "scanner/utilities/rfstd44.seq"),
        "ppl": _sha256(stock_ppl_path),
        "ppr": _sha256(stock_ppr_path),
    }
    if any(direct_hashes.get(name) != digest
           for name, digest in expected_direct_hashes.items()):
        raise RuntimeError("Direct-neighbor EventBloch report has stale input hashes")
    direct_checks = [max(float(delta), 0.0)
                     for condition in direct_neighbor.get("conditions", [])
                     for delta in condition.get("candidate_minus_stock_one_minus_mz", {}).values()]
    if (not direct_checks or not all(math.isfinite(value) for value in direct_checks) or
            max(direct_checks) > NEIGHBOR_DEPLETION_LIMIT):
        raise RuntimeError("Direct-neighbor EventBloch depletion check is missing or exceeds its limit")

    parity = _load_json(DOC / "rf_pair_model_parity.json")
    parity_hashes = parity.get("sha256", {})
    if parity_hashes.get("docs/v184/rf_pair_design.npz") != design_hash:
        raise RuntimeError("Model-parity report does not match the current RF design NPZ")
    error_limit = parity.get("max_absolute_error_limit")
    parity_cases = parity.get("cases", [])
    selected_cases = [case for case in parity_cases
                      if case.get("pulse_set") == "selected_pair"]
    if (not isinstance(error_limit, (int, float)) or not math.isfinite(float(error_limit)) or
            not parity_cases or not selected_cases):
        raise RuntimeError("Model-parity report lacks a limit or required cases")
    for case in parity_cases:
        error = case.get("max_complex_mxy_abs_error")
        if (not isinstance(error, (int, float)) or not math.isfinite(float(error)) or
                float(error) > float(error_limit)):
            raise RuntimeError("A model-parity case failed its EventBloch error limit")

    train_reports = []
    for path in sorted((DOC / "validation").glob("rf_pair_train*.json")):
        report = _load_json(path)
        hashes = report.get("input_sha256", {})
        required = {
            "scanner/FSE_dwi_CPMG_non_CPMG_twoTE-1.84_newrf.ppl": ppl_hash,
            "scanner/FSE_dwi_CPMG_non_CPMG_twoTE-1.84_newrf.ppr": ppr_hash,
            **asset_hashes,
        }
        if all(hashes.get(name) == digest for name, digest in required.items()):
            disposition = str(report.get("candidate_disposition", "")).lower()
            if "reject" not in disposition:
                train_reports.append(path)
    if not train_reports:
        raise RuntimeError("No current, non-rejected full-train report matches the PPL/PPR/RF assets")
    train_report_path = train_reports[-1]
    train_report = _load_json(train_report_path)
    late_ratios = [float(case["paired"]["pair_to_stock_late_echo_ratio"])
                   for modes in train_report.get("conditions", {}).values()
                   for cases in modes.values()
                   for case in cases.values()]
    if not late_ratios:
        raise RuntimeError("Current full-train report contains no late-echo results")
    if not all(math.isfinite(value) for value in late_ratios):
        raise RuntimeError("Full-train report contains a non-finite late-echo ratio")
    nominal_late_ratios = {
        mode: {
            etl: float(train_report["conditions"][etl][mode]["b1_1.0_df_+0"]
                       ["paired"]["pair_to_stock_late_echo_ratio"])
            for etl in ("8", "16", "32")
        }
        for mode in ("CPMG_reference", "nonCPMG_reference")
    }

    timing = _load_json(DOC / "validation/rf_pair_timing.json")
    timing_hashes = timing.get("input_sha256", {})
    expected_timing_hashes = {
        "scanner/FSE_dwi_CPMG_non_CPMG_twoTE-1.84.ppl": _sha256(
            ROOT / "scanner/FSE_dwi_CPMG_non_CPMG_twoTE-1.84.ppl"),
        "scanner/FSE_dwi_CPMG_non_CPMG_twoTE-1.84_newrf.ppl": ppl_hash,
        "scanner/FSE_dwi_CPMG_non_CPMG_twoTE-1.84_newrf.ppr": ppr_hash,
        "scanner/utilities/rfstd44.seq": _sha256(ROOT / "scanner/utilities/rfstd44.seq"),
        **asset_hashes,
    }
    if any(timing_hashes.get(name) != digest
           for name, digest in expected_timing_hashes.items()):
        raise RuntimeError("Timing report has stale PPL/PPR/RF asset hashes")
    timing_summary = timing.get("summary", {})
    if (timing_summary.get("passed") is not True or
            timing_summary.get("failed_hazard_or_relative_drift_cases")):
        raise RuntimeError("Source-mapped RF timing report did not pass all modeled cases")

    regression_path = DOC / "validation/regression.xml"
    if not regression_path.is_file():
        raise FileNotFoundError(f"Required regression XML is missing: {regression_path}")
    root = ET.parse(regression_path).getroot()
    suites = [root] if root.tag == "testsuite" else list(root.iter("testsuite"))
    if not suites:
        raise RuntimeError("Regression XML contains no test suites")
    failures = errors = skipped = 0
    for suite in suites:
        failures += int(suite.attrib.get("failures", 0))
        errors += int(suite.attrib.get("errors", 0))
        skipped += int(suite.attrib.get("skipped", 0))
    skipped_cases = sum(1 for _ in root.iter("skipped"))
    if skipped_cases:
        skipped = skipped_cases
    if failures or errors or skipped:
        raise RuntimeError(
            f"Regression XML is not clean: failures={failures}, errors={errors}, skipped={skipped}"
        )
    testcase_count = sum(1 for _ in root.iter("testcase"))
    suite_reported_tests = sum(int(suite.attrib.get("tests", 0)) for suite in suites)

    return {
        "design_sha256": design_hash,
        "paired_ppl_sha256": ppl_hash,
        "paired_ppr_sha256": ppr_hash,
        "neighbor_bands_checked": checked_bands,
        "max_neighbor_extra_depletion": max_neighbor_extra,
        "max_direct_neighbor_extra_depletion": max(direct_checks),
        "train_report": train_report_path.relative_to(ROOT).as_posix(),
        "late_echo_ratio_range": [min(late_ratios), max(late_ratios)],
        "nominal_late_echo_ratios": nominal_late_ratios,
        "timing_report": (DOC / "validation/rf_pair_timing.json").relative_to(ROOT).as_posix(),
        "timing_cases": timing_summary.get("case_count"),
        "regression_testcase_entries": testcase_count,
        "regression_suite_reported_tests": suite_reported_tests,
        "regression": {"failures": failures, "errors": errors, "skipped": skipped},
    }


def _unique(paths):
    return sorted({p.resolve() for p in paths}, key=lambda p: p.as_posix().lower())


def build():
    evidence = validate_final_evidence()
    design_path = DOC / "rf_pair_design.json"
    design_npz = DOC / "rf_pair_design.npz"
    design_metrics = json.loads(design_path.read_text(encoding="utf-8"))
    source = sorted((ROOT / "scanner").glob("FSE_dwi_CPMG_non_CPMG_twoTE-1.84*.ppl"))
    # Include every currently generated v1.84 PPR (ETL 8/16/32, main and
    # phantom), so adding another ETL seed does not require a manifest edit.
    protocols = sorted((ROOT / "scanner").glob("FSE_dwi_CPMG_non_CPMG_twoTE-1.84*.ppr"))
    rf_assets = [ROOT / "scanner/rf/v184_exc90.seq",
                 ROOT / "scanner/rf/v184_ref180.seq"]
    historical = [ROOT / "scanner/rf/v184_profile_rf.seq"]
    docs = [DOC / name for name in (
        "README.md", "CALIBRATION.md", "rf_install.md", "chess.md",
        "diagnostics.json", "protocol_seed_v183.ppr", "rf_design.json",
        "rf_design.npz", "rf_train.json", "rf_profiles.png", "rf_train.png",
        "static_audit.json", "rf_blend_sweep.json", "pair_static_audit.json",
        "rf_pair_design.json", "rf_pair_design.npz", "rf_pair_build_log.json",
        "rf_pair_library_manifest.json", "rf_pair_model_parity.json",
        "rf_pair_profiles.json", "rf_pair_profiles.png",
        "rf_pair_waveforms.png", "rf_pair_sensitivity.json",
        "rf_pair_neighbor_eventbloch_verification.json",
    )]
    archive_suffixes = {".json", ".npz", ".md", ".png", ".seq"}
    pair_research = [path for path in (DOC / "pair_research").rglob("*")
                     if path.is_file() and path.suffix.lower() in archive_suffixes]
    validation = list((DOC / "validation").rglob("*.json"))
    validation += list((DOC / "validation").rglob("*.xml"))
    builders = [ROOT / "examples" / name for name in (
        "build_v184_ppl.py", "build_v184_rf_pair_library.py",
        "design_v184_rf_pair.py", "validate_v184.py",
        "validate_v184_chess.py", "validate_v184_rf_pair.py",
        "validate_v184_rf_train.py", "audit_v184_timing.py",
        "check_v184_rf_pair_model.py", "check_v184_rf_pair_sensitivity.py",
        "report_v184_rf_pair.py",
        "package_v184.py",
        # Keep the earlier one-frame experiment reproducible as historical
        # research, but do not select it in the current paired PPL.
        "build_v184_rf_library.py", "design_v184_rf.py",
        "sweep_v184_rf_blend.py", "v184_rf_tools.py",
    )]
    files = _unique(source + protocols + rf_assets + historical + docs +
                    pair_research + validation + builders + [
                        ROOT / "docs/v19/reference_rf/toolbox/"
                        "Spectral-Spatial-RF-Pulse-Design-master/LICENSE"])
    missing = [p for p in files if not p.is_file()]
    if missing:
        raise FileNotFoundError("Missing v1.84 package inputs: " + ", ".join(str(p) for p in missing))
    required_sources = {"FSE_dwi_CPMG_non_CPMG_twoTE-1.84.ppl",
                        "FSE_dwi_CPMG_non_CPMG_twoTE-1.84_newrf.ppl"}
    if not required_sources.issubset({p.name for p in source}):
        raise FileNotFoundError("Both stock and paired-RF v1.84 PPL sources are required")
    if not any(p.name.endswith("_etl16.ppr") for p in protocols) or not any(p.name.endswith("_etl32.ppr") for p in protocols):
        raise FileNotFoundError("ETL 16 and ETL 32 protocol seeds are required in the v1.84 source package")

    hashes = {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
              for p in files}
    manifest = {
        "status": "Source candidate; vendor compilation and scanner qualification pending",
        "release_evidence": evidence,
        "stock_rf_is_default": True,
        "rf_candidate": {
            "type": "separate excitation/refocusing pair",
            "excitation": {"file": "scanner/rf/v184_exc90.seq", "frame": "v184_exc90",
                           "newshape": 18, "nominal_flip_deg": 90},
            "refocusing": {"file": "scanner/rf/v184_ref180.seq", "frame": "v184_ref180",
                           "newshape": 19, "nominal_flip_deg": 180,
                           "use": "diffusion-preparation and full echo train"},
            "each_frame": {"active_samples": 666, "dwell_us": 2,
                           "active_duration_us": 1332, "zero_guard_samples": 2,
                           "signed_area_dac_samples": 307705},
            "design_file": "docs/v184/rf_pair_design.npz",
            "design_sha256": hashlib.sha256(design_npz.read_bytes()).hexdigest(),
            "selection": design_metrics.get("selection"),
            "waveform_metrics": {
                "excitation_peak_dac": design_metrics["excitation"]["peak_dac"],
                "excitation_energy_relative_to_stock": design_metrics["excitation"]["relative_stock_energy"],
                "refocusing_peak_dac": design_metrics["refocusing"]["peak_dac"],
                "refocusing_energy_relative_to_stock": design_metrics["refocusing"]["relative_stock_energy"],
                "soft_signal_penalty_target": design_metrics.get("snr_penalty_target_relative_to_stock"),
                "soft_target_is_not_a_guaranteed_floor": design_metrics.get("snr_penalty_is_not_a_guaranteed_constraint", True),
            },
            "performance_claim": "Full-train modeled changes are modest and mixed, with no compelling overall RF winner; stock remains default pending scanner qualification.",
            "qualification_limits": [
                "Source-mapped EventBloch and timing models only; no vendor compilation or WavEd load confirmation.",
                "No physical transmit calibration, measured B1/B0 maps, or scanner image-quality result for the replacement RF.",
                "Neighbor bands are simulated independently; no navigator history, prior-slice history, or simultaneous three-slice cross-talk model.",
            ],
            "full_train_model_summary": {
                "late_echo_pair_to_stock_ratio_range": evidence["late_echo_ratio_range"],
                "nominal_late_echo_pair_to_stock_ratio": evidence["nominal_late_echo_ratios"],
                "report": evidence["train_report"],
            },
            "flip_angles_are_nominal": True,
            "train_design": "one shared refocusing shape across the complete ETL; final optimization metrics pending",
        },
        "protocols": [p.relative_to(ROOT).as_posix() for p in protocols],
        "design_and_build_inputs": [p.relative_to(ROOT).as_posix() for p in builders + pair_research],
        "validation_artifacts": [p.relative_to(ROOT).as_posix() for p in validation],
        "evidence_summary": evidence,
        "historical_single_frame_rf_preserved": True,
        "files": hashes,
    }
    path = DOC / "package_manifest.json"
    path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    output = DOC / "v184_source_candidate.zip"
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for item in files + [path]:
            archive.write(item, item.relative_to(ROOT).as_posix())
    with zipfile.ZipFile(output) as archive:
        for name, digest in hashes.items():
            if hashlib.sha256(archive.read(name)).hexdigest() != digest:
                raise RuntimeError("Package readback mismatch: " + name)
    package_hash = _sha256(output)
    print(output)
    print(f"{len(files) + 1} files; every payload hash verified")
    print(f"SHA-256 {package_hash}")


if __name__ == "__main__":
    build()
