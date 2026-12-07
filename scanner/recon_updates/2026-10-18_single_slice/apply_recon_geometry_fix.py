"""Patch the MR computer's existing recon, preserving its paths and settings.

Place beside bare_bones_recon_fse.py and run with Python 3.9 or newer.
Only the single-slice NIfTI geometry handling changes. No MRD is modified.
"""
from pathlib import Path
import sys


def patch_source(source):
    if ('slice_mm = read_thickness(header_text)' in source
            and 'if n == 1 and offsets.size == 1:' in source):
        return source
    edits = [
        ('        dz_mm, z0_mm = slice_axis(offsets, slice_mm, no_slices)',
         '        # Single-slice NIfTI fix: separation may be zero.\n'
         '        if no_slices == 1:\n'
         '            slice_mm = read_thickness(header_text)\n'
         '        dz_mm, z0_mm = slice_axis(offsets, slice_mm, no_slices)'),
        ('    if offsets.size == n and n > 1:',
         '    if n == 1 and offsets.size == 1:\n'
         '        return slice_mm, float(offsets[0])\n'
         '    if offsets.size == n and n > 1:'),
    ]
    for before, after in edits:
        if source.count(before) != 1:
            raise ValueError('Recon layout differs from the reported version; '
                             'no file has been changed. Missing/ambiguous: ' + before.strip())
        source = source.replace(before, after, 1)
    return source


def main():
    target = (Path(sys.argv[1]) if len(sys.argv) > 1 else
              Path(__file__).resolve().with_name('bare_bones_recon_fse.py')).resolve()
    original = target.read_bytes()
    encoding = 'utf-8'
    try:
        text = original.decode(encoding)
    except UnicodeDecodeError:
        encoding = 'latin1'
        text = original.decode(encoding)
    newline = '\r\n' if b'\r\n' in original else '\n'
    normalized = text.replace('\r\n', '\n')
    fixed = patch_source(normalized)
    if fixed == normalized:
        print('Single-slice geometry fix is already installed. Nothing changed.')
        return
    updated = fixed.replace('\n', newline).encode(encoding)
    compile(updated, str(target), 'exec')
    backup = target.with_name(target.name + '.before_single_slice_fix.bak')
    if not backup.exists():
        backup.write_bytes(original)
    target.write_bytes(updated)
    print('Patched: ' + str(target))
    print('Backup:  ' + str(backup))
    print('Your data paths and navigator settings were preserved.')
    print('Now rerun your usual bare_bones_recon_fse.py command on the existing MRD.')


if __name__ == '__main__':
    main()
