import json
from pathlib import Path
import sys
import tempfile
import unittest

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from dwfse.vendor_seq import decode, user_files  # noqa: E402
from examples.build_v184_rf_library import (  # noqa: E402
    ACTIVE_SAMPLES,
    FRAME_NAME,
    TEMPLATE,
    TEXT_NAME,
    WAIT_TICKS,
    build_library,
)


def symmetric_samples() -> np.ndarray:
    half = np.arange(1, ACTIVE_SAMPLES // 2 + 1, dtype=np.int16)
    return np.concatenate((half, half[::-1]))


class V184RfLibraryTests(unittest.TestCase):
    def write_design(self, path: Path, samples: np.ndarray) -> None:
        np.savez_compressed(
            path,
            samples=samples,
            metrics_json=np.array(json.dumps({"design": "unit-test fixture", "verified": False})),
        )

    def test_full_clone_changes_only_target_frame_and_roundtrips_embedded_text(self):
        with tempfile.TemporaryDirectory() as temp:
            temp_dir = Path(temp)
            design_path = temp_dir / "rf_design.npz"
            output_path = temp_dir / "v184_profile_rf.seq"
            samples = symmetric_samples()
            self.write_design(design_path, samples)

            result = build_library(TEMPLATE, design_path, output_path)
            original = decode(TEMPLATE)
            updated = decode(output_path)

            self.assertEqual(result["status"].split(";")[0], "Packaged and locally round-tripped")
            self.assertEqual(len(original.frames), 16)
            self.assertEqual(len(updated.frames), len(original.frames))
            self.assertEqual(result["template_sha256"], "c84c023a8bbcd676e81a6308774570b973ee9d5cb525dcfe706589b88544df29")
            for before, after in zip(original.frames, updated.frames):
                self.assertEqual((before.name, before.wait_ticks), (after.name, after.wait_ticks))
                if before.name != FRAME_NAME:
                    np.testing.assert_array_equal(before.words, after.words)
                    self.assertEqual(before.expressions, after.expressions)
                else:
                    self.assertEqual(after.wait_ticks, WAIT_TICKS)
                    self.assertEqual(len(after.records), ACTIVE_SAMPLES + 2)
                    np.testing.assert_array_equal(after.samples, np.r_[0, samples, 0])
                    np.testing.assert_array_equal(before.records[:, 0] & 0xF000, after.records[:, 0] & 0xF000)
                    np.testing.assert_array_equal(before.records[:, 1:], after.records[:, 1:])
                    np.testing.assert_array_equal(before.records[[0, -1]], after.records[[0, -1]])
                    self.assertEqual(after.expressions[0], b'668,user("v184rf.txt");\0')
                    self.assertEqual(before.expressions[1:], after.expressions[1:])

            (embedded_name, embedded_text), = user_files(updated)
            self.assertEqual(embedded_name, TEXT_NAME)
            rows = embedded_text.decode("ascii").split("\r\n")
            self.assertEqual(rows[0], "668 1")
            self.assertEqual([int(x) for x in rows[1:-1]], np.r_[0, samples, 0].tolist())

    def test_missing_design_file_has_actionable_error(self):
        with tempfile.TemporaryDirectory() as temp:
            missing = Path(temp) / "missing.npz"
            with self.assertRaisesRegex(FileNotFoundError, "design_v184_rf.py"):
                build_library(TEMPLATE, missing, Path(temp) / "out.seq")

    def test_rejects_invalid_sample_contracts(self):
        cases = (
            (np.zeros(ACTIVE_SAMPLES - 1, dtype=np.int16), "length 666"),
            (np.zeros(ACTIVE_SAMPLES, dtype=float), "integer signed-DAC"),
            (np.full(ACTIVE_SAMPLES, 2048, dtype=np.int32), "-2047..2047"),
            (np.r_[np.ones(ACTIVE_SAMPLES // 2, dtype=np.int16), np.zeros(ACTIVE_SAMPLES // 2, dtype=np.int16)], "time-symmetric"),
        )
        for samples, error in cases:
            with self.subTest(error=error), tempfile.TemporaryDirectory() as temp:
                design_path = Path(temp) / "rf_design.npz"
                self.write_design(design_path, samples)
                with self.assertRaisesRegex(ValueError, error):
                    build_library(TEMPLATE, design_path, Path(temp) / "out.seq")


if __name__ == "__main__":
    unittest.main()
