"""Package the designed v1.84 excitation/refocusing pair as WavEd libraries.

The design archive is the source of signed, quantized samples. This script
packages those samples into separate one-frame libraries and records exact
round-trip and provenance checks; it does not establish scanner calibration.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "scanner/utilities/rfstd44.seq"
DESIGN = ROOT / "docs/v184/rf_pair_design.npz"
OUTPUT_DIR = ROOT / "scanner/rf"
MANIFEST = ROOT / "docs/v184/rf_pair_library_manifest.json"

ACTIVE_SAMPLES = 666
WAIT_TICKS = 20  # 2 us per sample; scanner tick is 0.1 us.
STOCK_SIGNED_AREA = 307705
AREA_RELATIVE_TOLERANCE = 0.001

PULSES = (
    {
        "key": "excitation_samples",
        "flip_deg": 90,
        "frame_name": "v184_exc90",
        "text_name": "v184ex.txt",
    },
    {
        "key": "refocusing_samples",
        "flip_deg": 180,
        "frame_name": "v184_ref180",
        "text_name": "v184ref.txt",
    },
)

sys.path.insert(0, str(ROOT))
from dwfse.vendor_seq import decode, user_files, user_rf_library  # noqa: E402


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def load_design(path: Path = DESIGN) -> tuple[dict[str, np.ndarray], dict]:
    """Read and validate the two fixed-length integer waveforms and metrics."""
    if not path.is_file():
        raise FileNotFoundError(f"RF pair design input is missing: {path}")
    with np.load(path, allow_pickle=False) as archive:
        required = {pulse["key"] for pulse in PULSES} | {"metrics_json"}
        missing = required.difference(archive.files)
        if missing:
            raise ValueError(f"RF pair design archive is missing keys: {sorted(missing)}")

        arrays: dict[str, np.ndarray] = {}
        for pulse in PULSES:
            key = pulse["key"]
            samples = np.asarray(archive[key])
            if samples.shape != (ACTIVE_SAMPLES,):
                raise ValueError(f"{key} must have shape ({ACTIVE_SAMPLES},), got {samples.shape}")
            if not np.issubdtype(samples.dtype, np.integer):
                raise ValueError(f"{key} must contain integer signed-DAC samples")
            if np.any(samples < -2047) or np.any(samples > 2047):
                raise ValueError(f"{key} contains values outside the signed 12-bit range")
            samples = samples.astype(np.int16, copy=True)
            signed_area = int(samples.astype(np.int64).sum())
            if signed_area == 0:
                raise ValueError(f"{key} has zero signed area")
            arrays[key] = samples

        raw_metrics = np.asarray(archive["metrics_json"])
        if raw_metrics.shape != ():
            raise ValueError("metrics_json must be a scalar JSON string")
        value = raw_metrics.item()
        if isinstance(value, bytes):
            value = value.decode("utf-8")
        if not isinstance(value, str):
            raise ValueError("metrics_json must contain a JSON string")
        metrics = json.loads(value)
        if not isinstance(metrics, dict):
            raise ValueError("metrics_json must decode to a JSON object")
    return arrays, metrics


def _check_area(samples: np.ndarray, flip_deg: int, key: str) -> dict:
    """Compare each pair member with stock area, allowing 0.1% error."""
    area = int(samples.astype(np.int64).sum())
    # The PPL applies independent nominal scale multipliers of 594 and 1188.
    # Both stored waveforms therefore use the stock signed area; the refocusing
    # pulse receives twice the multiplier at runtime.
    reference = STOCK_SIGNED_AREA
    relative_error = abs(area - reference) / reference
    if area <= 0:
        raise ValueError(f"{key} must have positive nonzero signed area")
    if relative_error > AREA_RELATIVE_TOLERANCE:
        raise ValueError(
            f"{key} signed area {area} differs from {flip_deg}-degree stock reference "
            f"{reference} by {relative_error:.3%} (limit {AREA_RELATIVE_TOLERANCE:.1%})"
        )
    return {
        "signed_area_dac_samples": area,
        "reference_signed_area_dac_samples": reference,
            "relative_error_vs_stock_area": relative_error,
    }


def _validate_library(template, library, pulse: dict, samples: np.ndarray) -> None:
    """Require exact samples, controls, guards, aliases, and one embedded file."""
    restored = decode(library.encode())
    if restored.format_id != template.format_id or restored.header_value != template.header_value:
        raise AssertionError("WavEd library header does not match RFstd44")
    if restored.titles != template.titles:
        raise AssertionError("WavEd library titles do not match RFstd44")
    if len(restored.frames) != 1:
        raise AssertionError("Each RF asset must contain exactly one frame")
    frame = restored.frame(pulse["frame_name"])
    expected = np.concatenate((np.array([0], dtype=np.int16), samples, np.array([0], dtype=np.int16)))
    if frame.wait_ticks != WAIT_TICKS:
        raise AssertionError("RF frame dwell changed")
    if not np.array_equal(frame.samples, expected):
        raise AssertionError("Signed DAC samples or zero guards did not round-trip exactly")
    if len(frame.records) != ACTIVE_SAMPLES + 2 or frame.samples[[0, -1]].tolist() != [0, 0]:
        raise AssertionError("RF frame must have one zero guard at each end")
    if frame.expressions[0] != f'{len(expected)},user("{pulse["text_name"]}");\0'.encode("ascii"):
        raise AssertionError("Amplitude expression does not alias the embedded sample file")
    files = user_files(restored)
    if len(files) != 1 or files[0][0] != pulse["text_name"]:
        raise AssertionError("RF library must contain its one expected embedded user file")
    lines = files[0][1].decode("ascii").split("\r\n")
    if lines[0] != f"{len(expected)} 1" or [int(x) for x in lines[1:-1]] != expected.astype(int).tolist():
        raise AssertionError("Embedded user-file samples do not exactly match frame samples")


def build(
    template_path: Path = TEMPLATE,
    design_path: Path = DESIGN,
    output_dir: Path = OUTPUT_DIR,
    manifest_path: Path = MANIFEST,
) -> dict:
    if not template_path.is_file():
        raise FileNotFoundError(f"RFstd44 template is missing: {template_path}")
    template_bytes = template_path.read_bytes()
    template = decode(template_bytes)
    if template.format_id != 6:
        raise ValueError("RFstd44 template must use the four-channel WavEd format")
    stock_frame = template.frame("3lobe_sinc_3kHz")
    if int(stock_frame.samples.astype(np.int64).sum()) != STOCK_SIGNED_AREA:
        raise ValueError("RFstd44 stock signed area changed from the 307705 contract")

    arrays, metrics = load_design(design_path)
    areas = {
        pulse["key"]: _check_area(arrays[pulse["key"]], pulse["flip_deg"], pulse["key"])
        for pulse in PULSES
    }
    design_bytes = design_path.read_bytes()
    manifest = {
        "status": "Locally packaged and exact-round-tripped; WavEd/compiler/console loading and RF calibration are unverified",
        "design_authorship": "The paired RF design and its metrics are authored by the design workflow that produced rf_pair_design.npz.",
        "protocol_authorship": "The v1.84 PPL is authored by examples/build_v184_ppl.py; this RF packaging script does not edit it.",
        "template": {
            "path": str(template_path.relative_to(ROOT)).replace("\\", "/") if template_path.is_relative_to(ROOT) else str(template_path),
            "sha256": sha256_bytes(template_bytes),
            "stock_frame": "3lobe_sinc_3kHz",
            "stock_signed_area_dac_samples": STOCK_SIGNED_AREA,
        },
        "design_contract": {
            "path": str(design_path.relative_to(ROOT)).replace("\\", "/") if design_path.is_relative_to(ROOT) else str(design_path),
            "sha256": sha256_bytes(design_bytes),
            "required_keys": ["excitation_samples", "refocusing_samples", "metrics_json"],
            "active_samples_per_pulse": ACTIVE_SAMPLES,
            "sample_type": "integer signed DAC, -2047..2047",
            "metrics": metrics,
        },
        "acquisition_contract": {
            "wait_ticks": WAIT_TICKS,
            "tick_us": 0.1,
            "dwell_us": WAIT_TICKS * 0.1,
            "active_duration_us": ACTIVE_SAMPLES * WAIT_TICKS * 0.1,
            "guard_samples_per_frame": 2,
            "stored_duration_us": (ACTIVE_SAMPLES + 2) * WAIT_TICKS * 0.1,
        },
        "calibration_assumption": "Signed DAC area scales linearly with RF rotation at equal board multiplier. Matching stock area is an area-based assumption only; per-pulse RF calibration and actual flip angles have not been measured.",
        "area_tolerance_relative": AREA_RELATIVE_TOLERANCE,
        "pulses": {},
        "all_samples_roundtrip_exact": True,
        "original_stock_library_untouched": True,
    }

    output_dir.mkdir(parents=True, exist_ok=True)
    for pulse in PULSES:
        samples = arrays[pulse["key"]]
        area = areas[pulse["key"]]
        library = user_rf_library(
            template, pulse["frame_name"],
            np.concatenate((np.array([0], dtype=np.int16), samples, np.array([0], dtype=np.int16))),
            WAIT_TICKS, pulse["text_name"],
        )
        _validate_library(template, library, pulse, samples)
        encoded = library.encode()
        output_path = output_dir / f"{pulse['frame_name']}.seq"
        output_path.write_bytes(encoded)
        frame = decode(encoded).frame(pulse["frame_name"])
        energy_dac2_samples = int(np.square(samples.astype(np.int64)).sum())
        manifest["pulses"][pulse["frame_name"]] = {
            "input_key": pulse["key"],
            "nominal_flip_deg": pulse["flip_deg"],
            "nominal_ppl_scale_multiplier": 1 if pulse["flip_deg"] == 90 else 2,
            "nominal_ppl_scale_control": "alpha=90" if pulse["flip_deg"] == 90 else "p180_scale=200",
            "path": str(output_path.relative_to(ROOT)).replace("\\", "/") if output_path.is_relative_to(ROOT) else str(output_path),
            "sha256": sha256_bytes(encoded),
            "samples_sha256": sha256_bytes(samples.astype("<i2", copy=False).tobytes()),
            "embedded_user_file": pulse["text_name"],
            "frame_alias": frame.expressions[0][:-1].decode("ascii"),
            "wait_ticks": frame.wait_ticks,
            "active_sample_count": ACTIVE_SAMPLES,
            "guard_sample_count": 2,
            "active_duration_us": ACTIVE_SAMPLES * WAIT_TICKS * 0.1,
            "stored_duration_us": len(frame.samples) * WAIT_TICKS * 0.1,
            **area,
            "signed_area_dac_us": area["signed_area_dac_samples"] * WAIT_TICKS * 0.1,
            "rf_energy_dac2_us": energy_dac2_samples * WAIT_TICKS * 0.1,
            "rf_energy_normalized_to_full_scale2_us": energy_dac2_samples / (2047 ** 2) * WAIT_TICKS * 0.1,
            "record_sha256": sha256_bytes(frame.words.tobytes()),
        }

    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    manifest["manifest_sha256"] = sha256_file(manifest_path)
    # Include the manifest's exact hash in a companion result returned to caller;
    # the manifest itself cannot contain its own stable hash.
    return manifest


def main() -> None:
    print(json.dumps(build(), indent=2))


if __name__ == "__main__":
    main()
