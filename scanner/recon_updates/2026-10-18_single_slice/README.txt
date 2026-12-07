Single-slice NIfTI geometry fix - 18 October 2026

Place apply_recon_geometry_fix.py beside your MR computer's existing
G:\J_Figger\scripts\bare_bones_recon_fse.py, then run:

python apply_recon_geometry_fix.py
python bare_bones_recon_fse.py

The patcher backs up the original as
bare_bones_recon_fse.py.before_single_slice_fix.bak and preserves local
filename/path and navigator settings. It changes only the single-slice
geometry handling. Running it twice is safe. If your script layout differs,
it stops without changing the file.

Cause: the new one-slice PPR correctly records zero inter-slice separation.
The recon used that pitch as the NIfTI z voxel scale, creating a singular
affine. One-slice export must use SLICE_THICKNESS (1 mm for stock E8), while
retaining the acquired slice center. Multislice center spacing is unchanged.
The raw acquisition is not damaged; rerun reconstruction, no rescan needed.

reference/bare_bones_recon_fse.py is the complete updated repository script.
Use the patcher to preserve your existing MR-computer settings rather than
replacing your script with the reference defaults.

Verified: real NIfTI save/load at 1.0/0.8 mm, center/off-center single slices;
wide multislice geometry; descriptive invalid-geometry rejection; complete
synthetic MRD reconstruction/export at dimensions [2,1,1,1,136,128].
Patcher preserves CRLF, local settings and backup; Python 3.9 syntax checked.
The actual MR computer and its raw MRD were not accessed.
