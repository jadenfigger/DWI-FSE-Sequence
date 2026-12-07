"""Build a full RFstd44 clone with the designed v1.84 imaging RF frame.

The source waveform is authored separately by ``examples/design_v184_rf.py``.
This builder only packages and validates its 666 signed-DAC samples; it does not
design a pulse or establish WavEd/compiler/console compatibility.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
import struct
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "scanner/utilities/rfstd44.seq"
DESIGN = ROOT / "docs/v184/rf_design.npz"
OUTPUT = ROOT / "scanner/rf/v184_profile_rf.seq"
FRAME_NAME = "3lobe_sinc_3kHz"
TEXT_NAME = "v184rf.txt"
ACTIVE_SAMPLES = 666
GUARD_SAMPLES = 2
WAIT_TICKS = 20  # 2 us per record; 0.1 us scanner ticks
NOMINAL_DURATION_US = 1332
NOMINAL_BANDWIDTH_HZ = 3000
EXPECTED_TEMPLATE_SHA256 = "c84c023a8bbcd676e81a6308774570b973ee9d5cb525dcfe706589b88544df29"

sys.path.insert(0, str(ROOT))
from dwfse.vendor_seq import Library, decode, user_files  # noqa: E402


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _metrics_from_design(npz: np.lib.npyio.NpzFile, design_path: Path) -> dict:
    """Read optional design metrics from the archive or its sibling JSON file."""
    if "metrics_json" in npz.files:
        raw = np.asarray(npz["metrics_json"])
        if raw.shape != ():
            raise ValueError("metrics_json must be a scalar JSON string")
        value = raw.item()
        if isinstance(value, bytes):
            value = value.decode("utf-8")
        if not isinstance(value, str):
            raise ValueError("metrics_json must contain a JSON string")
        metrics = json.loads(value)
    else:
        sidecar = design_path.with_suffix(".json")
        if not sidecar.is_file():
            raise ValueError("RF design must include metrics_json or a sibling .json file")
        metrics = json.loads(sidecar.read_text(encoding="utf-8"))
    if not isinstance(metrics, dict):
        raise ValueError("RF design metrics must be a JSON object")
    return metrics


def load_design(design_path: Path = DESIGN) -> tuple[np.ndarray, dict]:
    """Load the fixed-length, quantized waveform and its design metrics."""
    if not design_path.is_file():
        raise FileNotFoundError(
            f"RF design input is missing: {design_path}. Run examples/design_v184_rf.py first."
        )
    with np.load(design_path, allow_pickle=False) as archive:
        if "samples" not in archive.files:
            raise ValueError("RF design archive is missing the 'samples' array")
        samples = np.asarray(archive["samples"])
        if samples.ndim != 1 or samples.shape != (ACTIVE_SAMPLES,):
            raise ValueError(f"samples must be a one-dimensional array of length {ACTIVE_SAMPLES}")
        if not np.issubdtype(samples.dtype, np.integer):
            raise ValueError("samples must contain integer signed-DAC values")
        if np.any(samples < -2047) or np.any(samples > 2047):
            raise ValueError("samples must remain in the signed 12-bit range -2047..2047")
        samples = samples.astype(np.int16, copy=True)
        if not np.array_equal(samples, samples[::-1]):
            raise ValueError("samples must be exactly time-symmetric for the linear-phase contract")
        metrics = _metrics_from_design(archive, design_path)
    return samples, metrics


def _user_file_comment(library: Library, text_name: str, samples: np.ndarray) -> bytes:
    """Construct the single embedded WavEd user-file table used by opt90_as.seq."""
    if not re.fullmatch(r"[a-z0-9_]{1,8}\.txt", text_name):
        raise ValueError("Embedded user-file name must use the WavEd 8.3 ASCII form")
    encoded_name = text_name.encode("ascii") + b"\0"
    text = f"{len(samples)} 1\r\n".encode("ascii")
    text += b"".join(f"{int(value)}\r\n".encode("ascii") for value in samples)

    # The pointer is absolute in the library. Encode once without a comment to
    # obtain its final base, then use the same offsets as the supplied opt90_as.
    base = len(library.encode())
    return struct.pack(
        "<HHIII", 1, len(encoded_name), base + 16, len(text), base + 16 + len(encoded_name)
    ) + encoded_name + text


def build_library(
    template_path: Path = TEMPLATE,
    design_path: Path = DESIGN,
    output_path: Path = OUTPUT,
) -> dict:
    """Patch only the target frame's real amplitudes and embed editable samples."""
    if not template_path.is_file():
        raise FileNotFoundError(f"RFstd44 template is missing: {template_path}")
    template_hash = sha256(template_path)
    if template_hash != EXPECTED_TEMPLATE_SHA256:
        raise ValueError(f"RFstd44 template hash changed: {template_hash}")
    active, metrics = load_design(design_path)
    library = decode(template_path)
    if library.format_id != 6:
        raise ValueError("RFstd44 source is not the expected four-channel WavEd format")
    frame = library.frame(FRAME_NAME)
    records = frame.records
    if frame.wait_ticks != WAIT_TICKS or len(records) != ACTIVE_SAMPLES + GUARD_SAMPLES:
        raise ValueError("Target RF frame dwell or record count changed from the v18 contract")
    original_records = records.copy()
    original_expressions = frame.expressions
    original_guard_amplitudes = frame.samples[[0, -1]]
    if np.any(original_guard_amplitudes != 0):
        raise ValueError("Target RF frame no longer has zero-amplitude guard records")

    # Preserve the amplitude-channel control nibble and all other channel words.
    # The first/last records remain unchanged zero guards.
    sample_bits = active.astype(np.int32) & 0x0FFF
    records[1:-1, 0] = (records[1:-1, 0] & 0xF000) | sample_bits.astype(np.uint16)
    full_samples = np.concatenate((np.array([0], dtype=np.int16), active, np.array([0], dtype=np.int16)))
    expressions = list(original_expressions)
    expressions[0] = f'{len(full_samples)},user("{TEXT_NAME}");\0'.encode("ascii")
    frame.expressions = tuple(expressions)
    library.comment_data = _user_file_comment(library, TEXT_NAME, full_samples)

    encoded = library.encode()
    restored = decode(encoded)
    _validate_roundtrip(decode(template_path), restored, active)
    embedded_name, embedded_text = user_files(restored)[0]
    if embedded_name != TEXT_NAME:
        raise AssertionError("Embedded RF text name did not round-trip")
    embedded_lines = embedded_text.decode("ascii").split("\r\n")
    if embedded_lines[0] != f"{len(full_samples)} 1" or [int(x) for x in embedded_lines[1:-1]] != full_samples.tolist():
        raise AssertionError("Embedded RF samples do not match the binary amplitude samples")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_bytes(encoded)
    return {
        "status": "Packaged and locally round-tripped; WavEd/compiler/console loading and RF calibration remain unverified",
        "template_path": str(template_path.relative_to(ROOT)).replace("\\", "/"),
        "template_sha256": template_hash,
        "design_path": str(design_path.relative_to(ROOT)).replace("\\", "/") if design_path.is_relative_to(ROOT) else str(design_path),
        "design_sha256": sha256(design_path),
        "output_path": str(output_path.relative_to(ROOT)).replace("\\", "/") if output_path.is_relative_to(ROOT) else str(output_path),
        "output_sha256": hashlib.sha256(encoded).hexdigest(),
        "frame_name": FRAME_NAME,
        "active_samples": ACTIVE_SAMPLES,
        "guard_samples": GUARD_SAMPLES,
        "wait_ticks": WAIT_TICKS,
        "active_duration_us": NOMINAL_DURATION_US,
        "nominal_bandwidth_hz": NOMINAL_BANDWIDTH_HZ,
        "embedded_user_file": TEXT_NAME,
        "metrics": metrics,
        "other_frames_preserved": True,
        "control_words_and_guards_preserved": True,
    }


def _validate_roundtrip(original: Library, updated: Library, active: np.ndarray) -> None:
    if (original.format_id, original.header_value, original.titles) != (
        updated.format_id, updated.header_value, updated.titles
    ):
        raise AssertionError("Library header changed")
    if len(original.frames) != len(updated.frames):
        raise AssertionError("RF frame count changed")
    for old, new in zip(original.frames, updated.frames):
        if old.name != new.name or old.wait_ticks != new.wait_ticks or old.trailing_words != new.trailing_words:
            raise AssertionError(f"Frame metadata changed for {old.name}")
        if old.name != FRAME_NAME:
            if not np.array_equal(old.words, new.words) or old.expressions != new.expressions:
                raise AssertionError(f"Non-target frame changed: {old.name}")
            continue
        if old.records.shape != new.records.shape or len(old.records) != ACTIVE_SAMPLES + GUARD_SAMPLES:
            raise AssertionError("Target frame record layout changed")
        if old.expressions[1:] != new.expressions[1:]:
            raise AssertionError("Target frame non-amplitude expressions changed")
        if not np.array_equal(old.records[:, 0] & 0xF000, new.records[:, 0] & 0xF000):
            raise AssertionError("Target frame amplitude control words changed")
        if not np.array_equal(old.records[:, 1:], new.records[:, 1:]):
            raise AssertionError("Target frame frequency/phase/control words changed")
        expected = np.concatenate((np.array([0], dtype=np.int16), active, np.array([0], dtype=np.int16)))
        if not np.array_equal(new.samples, expected):
            raise AssertionError("Target frame signed amplitudes or guards changed")
        if not np.array_equal(old.records[[0, -1]], new.records[[0, -1]]):
            raise AssertionError("Target frame guard records changed")


def main() -> None:
    result = build_library()
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
