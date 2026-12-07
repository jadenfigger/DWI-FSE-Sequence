"""Single-slice protocols may have zero inter-slice separation."""
from pathlib import Path
import json
import struct
import subprocess
import sys

import nibabel as nib
import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scanner/recon'))
import bare_bones_recon_fse as recon


@pytest.mark.parametrize('offset', [0.0, -2.8, 2.8])
@pytest.mark.parametrize('thickness', [1.0, 0.8])
def test_single_plane_zero_pitch_exports_real_nifti(tmp_path, offset, thickness):
    header = (f':FOV 35\n:SLICE_THICKNESS gs_var, -1377, {thickness}\n'
              ':SLICE_SEPARATION slice_offset, 0, 0\n'
              f':FOV_OFFSETS 1\n, 0, 0, {offset}\n:VAR alpha, 90\n')
    fov, pitch = recon.read_geometry(header)
    assert pitch == 0
    dz, z0 = recon.slice_axis(recon.read_slice_offsets(header),
                              recon.read_thickness(header), 1)
    path = tmp_path / 'single.nii.gz'
    recon.write_nifti(np.ones((128, 128, 1, 2)), path, fov, dz, z0)
    image = nib.load(path)
    np.testing.assert_allclose(image.header.get_zooms()[:3], [35/128, 35/128, thickness])
    assert image.shape == (128, 128, 1, 2)
    assert image.affine[2, 3] == pytest.approx(offset)
    assert np.linalg.det(image.affine[:3, :3]) != 0


def test_multislice_uses_center_spacing_not_thickness():
    dz, z0 = recon.slice_axis(np.array([-2.8, 0., 2.8]), 1., 3)
    assert (dz, z0) == (2.8, -2.8)


def test_invalid_geometry_reports_reason_before_nibabel(tmp_path):
    with pytest.raises(ValueError, match='nonzero finite'):
        recon.write_nifti(np.ones((8, 8, 1)), tmp_path/'invalid.nii.gz', 35., 0., 0.)


def test_stock_e8_two_volume_mrd_exports_with_zero_separation(tmp_path, monkeypatch):
    ppr = (ROOT / 'experiments/2026-10-18_v184_scan_plan_console_fixed'
           '/FSE-DWI_10-18-2026_v184_test02_stock_E8'
           '/FSE-DWI_10-18-2026_v184_test02_stock_E8.ppr')
    text = ppr.read_bytes().decode('latin1')
    binary = bytearray(512)
    struct.pack_into('<4i', binary, 0, 128, 136, 1, 1)
    struct.pack_into('<H', binary, 18, 0x15)
    struct.pack_into('<2i', binary, 152, 1, 2)
    rng = np.random.default_rng(7)
    floats = rng.normal(size=(2, 136, 128, 2)).astype('<f4')
    mrd = tmp_path / 'stock_e8.MRD'
    mrd.write_bytes(binary + floats.tobytes() + bytes(120) + text.encode('latin1'))
    monkeypatch.setattr(recon, 'save_images_mode', None)
    monkeypatch.setattr(recon, 'save_nifti', True)
    monkeypatch.setattr(recon, 'nav_print', 'off')
    # The regression concerns MRD loading and real NIfTI export; no physics
    # computation/nominal fallback is used as evidence for the geometry fix.
    monkeypatch.setattr(recon, 'effective_b', lambda *a, **kw: {})
    monkeypatch.setattr(recon, 'write_b_sidecars', lambda *a, **kw: None)
    out = tmp_path / 'recon'
    result = recon.run_recon(mrd, out)
    image = nib.load(out / 'stock_e8.nii.gz')
    metadata = json.loads((out / 'stock_e8.json').read_text())
    assert result['image'].shape == (128, 128, 1, 2)
    np.testing.assert_allclose(image.header.get_zooms()[:3], [35/128, 35/128, 1.])
    assert metadata['SliceSpacing_mm'] == 1.


def test_mr_computer_patcher_preserves_local_settings_and_backup(tmp_path):
    source = (ROOT/'scanner/recon/bare_bones_recon_fse.py').read_text(encoding='utf8')
    source = source.replace('    if n == 1 and offsets.size == 1:\n'
                            '        return slice_mm, float(offsets[0])\n', '')
    source = source.replace('        if no_slices == 1:\n'
                            '            slice_mm = read_thickness(header_text)\n', '')
    source = source.replace('nav_mode        = "auto"', 'nav_mode        = "deramp"')
    original = source.replace('\n', '\r\n').encode('utf8')
    target = tmp_path/'bare_bones_recon_fse.py'
    target.write_bytes(original)
    patcher = ROOT/'scanner/recon_updates/2026-10-18_single_slice/apply_recon_geometry_fix.py'
    subprocess.run([sys.executable, str(patcher), str(target)], check=True)
    updated = target.read_bytes()
    assert b'nav_mode        = "deramp"' in updated
    assert b'slice_mm = read_thickness(header_text)' in updated
    assert b'\n' not in updated.replace(b'\r\n', b'')
    backup = target.with_name(target.name+'.before_single_slice_fix.bak')
    assert backup.read_bytes() == original
    subprocess.run([sys.executable, str(patcher), str(target)], check=True)
    assert target.read_bytes() == updated
    assert backup.read_bytes() == original
