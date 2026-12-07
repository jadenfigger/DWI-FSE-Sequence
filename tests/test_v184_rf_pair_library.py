"""Contract tests for packaging the v1.84 real RF pulse pair."""
from __future__ import annotations

import json
from pathlib import Path
import sys

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from dwfse.vendor_seq import decode, user_files  # noqa: E402
from examples import build_v184_rf_pair_library as builder  # noqa: E402


def _area_matched() -> np.ndarray:
    samples = np.full(builder.ACTIVE_SAMPLES, 462, dtype=np.int16)
    samples[:13] += 1
    assert int(samples.sum()) == builder.STOCK_SIGNED_AREA
    return samples


def _write_design(path: Path, *, excitation=None, refocusing=None, metrics="{}") -> None:
    values = {
        "excitation_samples": _area_matched() if excitation is None else excitation,
        "refocusing_samples": _area_matched() if refocusing is None else refocusing,
        "metrics_json": np.asarray(metrics),
    }
    np.savez(path, **values)


@pytest.fixture
def design_file(tmp_path: Path) -> Path:
    path = tmp_path / "rf_pair_design.npz"
    _write_design(path, metrics=json.dumps({"design": "test fixture", "objective": 1.25}))
    return path


def test_design_requires_both_pulses_and_scalar_metrics(tmp_path: Path) -> None:
    missing = tmp_path / "missing.npz"
    np.savez(missing, excitation_samples=_area_matched(), metrics_json=np.asarray("{}"))
    with pytest.raises(ValueError, match="refocusing_samples"):
        builder.load_design(missing)

    nonscalar = tmp_path / "nonscalar.npz"
    np.savez(
        nonscalar,
        excitation_samples=_area_matched(),
        refocusing_samples=_area_matched(),
        metrics_json=np.asarray(["{}"]),
    )
    with pytest.raises(ValueError, match="scalar"):
        builder.load_design(nonscalar)


@pytest.mark.parametrize(
    ("samples", "message"),
    [
        (np.zeros(builder.ACTIVE_SAMPLES - 1, dtype=np.int16), "shape"),
        (np.full(builder.ACTIVE_SAMPLES, 1.5), "integer"),
        (np.full(builder.ACTIVE_SAMPLES, 2048, dtype=np.int16), "12-bit"),
    ],
)
def test_design_rejects_malformed_sample_arrays(tmp_path: Path, samples, message: str) -> None:
    path = tmp_path / "invalid.npz"
    _write_design(path, excitation=samples)
    with pytest.raises(ValueError, match=message):
        builder.load_design(path)


def test_design_rejects_zero_or_mismatched_signed_area(tmp_path: Path) -> None:
    zero = np.zeros(builder.ACTIVE_SAMPLES, dtype=np.int16)
    zero_path = tmp_path / "zero.npz"
    _write_design(zero_path, excitation=zero)
    with pytest.raises(ValueError, match="zero signed area"):
        builder.load_design(zero_path)

    wrong_area = np.full(builder.ACTIVE_SAMPLES, 460, dtype=np.int16)
    wrong_path = tmp_path / "wrong_area.npz"
    _write_design(wrong_path, refocusing=wrong_area)
    arrays, _ = builder.load_design(wrong_path)
    with pytest.raises(ValueError, match="differs"):
        builder._check_area(arrays["refocusing_samples"], 180, "refocusing_samples")


def test_build_writes_two_guarded_one_frame_libraries_with_exact_aliases(
    design_file: Path, tmp_path: Path
) -> None:
    template_path = builder.TEMPLATE
    original_template = template_path.read_bytes()
    output_dir = tmp_path / "rf"
    manifest_path = tmp_path / "manifest.json"
    manifest = builder.build(
        template_path=template_path,
        design_path=design_file,
        output_dir=output_dir,
        manifest_path=manifest_path,
    )

    assert template_path.read_bytes() == original_template
    assert set(manifest["pulses"]) == {"v184_exc90", "v184_ref180"}
    assert manifest["all_samples_roundtrip_exact"] is True
    assert manifest["original_stock_library_untouched"] is True
    assert manifest["pulses"]["v184_ref180"]["signed_area_dac_samples"] == 307705
    assert manifest["pulses"]["v184_ref180"]["relative_error_vs_stock_area"] == 0
    assert json.loads(manifest_path.read_text(encoding="utf-8"))["design_contract"]["sha256"] == builder.sha256_file(design_file)

    expected_names = {
        "v184_exc90": ("v184ex.txt", "excitation_samples"),
        "v184_ref180": ("v184ref.txt", "refocusing_samples"),
    }
    for frame_name, (text_name, key) in expected_names.items():
        library_path = output_dir / f"{frame_name}.seq"
        library = decode(library_path)
        assert len(library.frames) == 1
        frame = library.frame(frame_name)
        expected = np.concatenate(([0], _area_matched(), [0])).astype(np.int16)
        assert frame.wait_ticks == 20
        assert len(frame.samples) == 668
        np.testing.assert_array_equal(frame.samples, expected)
        records = frame.records
        np.testing.assert_array_equal(records[:, 0] & 0xF000, np.full(668, 0x3000))
        np.testing.assert_array_equal(records[:, 1], np.full(668, 0xD000))
        np.testing.assert_array_equal(records[:-1, 2], np.full(667, 0x2000))
        assert records[-1, 2] == 0x6000
        np.testing.assert_array_equal(records[:, 3], np.full(668, 0x1000))
        assert frame.samples[0] == frame.samples[-1] == 0
        assert frame.expressions[0] == f'668,user("{text_name}");\0'.encode("ascii")
        assert len(user_files(library)) == 1
        assert user_files(library)[0][0] == text_name
        assert manifest["pulses"][frame_name]["frame_alias"] == f'668,user("{text_name}");'
        assert manifest["pulses"][frame_name]["active_duration_us"] == 1332.0
        assert manifest["pulses"][frame_name]["stored_duration_us"] == 1336.0

