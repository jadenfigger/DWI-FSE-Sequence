# Shared 18 October 2026 phantom data API

`oct18_common.py` reads the embedded acquired protocol and binary MRD. It does not change experiments, frozen PPLs, or scanner reconstruction files. All axis and diffusion-row indices are zero based.

```python
import sys
sys.path.insert(0, "docs/data")  # run from the repository root
import oct18_common as c

tag = "test9_directional_60_stock"
p = c.protocol(tag)
im = c.images(tag)  # [volume, slice/table-position, phase encode, readout]
ms = c.masks(tag)   # fixed physical water/oil/background/ghost/noise masks
water = [c.roi_mean(frame, ms.water) for frame in im[:, 1]]
beff = c.effective_b(tag)  # strict local PPL model; raises if model fails
```

## Data and geometry

| API | Result |
| --- | --- |
| `TAGS`, `SCANS`, `groups()` | 48 primary acquisitions in acquisition-time order; `SCANS` additionally exposes the aborted zero-data extra |
| `header(tag)`, `pvar(tag,name)`, `parr(tag,name)` | Embedded PPR text, scalar, or complete stored array |
| `protocol(tag)` | Acquired geometry, timing, RF/CHESS/phase settings, row timing after zero-inheritance, volume-to-row mapping, duration |
| `raw(tag)` | Complex64 `[volume,slice,raw_view,sample]`, acquisition order |
| `split(tag,volume,slice)` | Navigator trains, imaging lines, zero-based echo/shot and PE row indices, reordered k-space |
| `images_complex(tag)`, `images(tag)` | Complex64 / float32 magnitude `[volume,slice,PE,RO]`; both navigator corrections off |
| `view_contract_report(tag)` | Binary/embedded/notes raw-view-count comparison |
| `notes_diff(tag)`, `plan_diff(tag)` | Acquired vs notes/console PPR differences |
| `timing_check()` | Start-to-start intervals vs previous scan source-flow duration |

Raw binary dimensions are checked against embedded protocol before squeezing the singleton echo and second-view axes. Unsupported dimensions and all-zero data raise errors. Primary MRDs are selected explicitly by the full folder name, with the documented valid truncated `test4_highb_+2.MRD` exception. The aborted `test4_phase_-2.MRD` is never a primary and raises `ScanUnavailable`.

The raw-view contracts are: PE128/ETL8/nav1 = 136; PE128/ETL16/nav1 = 144; PE128/ETL32/nav1 = 160; PE64/ETL16/nav1 = 80; PE128/nav0 = 128; PE128/ETL16/nav2 = 153. Mode 2 stores 17 views per segment: a leading 16-echo volume navigator plus one extra row, then eight segments each containing 16 imaging lines plus a shot navigator. `split` returns the extra leading row separately, and removes every appended shot navigator before centric reordering.

Slice order is the embedded table/position order, independent of interleave acquisition order. The default slice for `scan_metrics` is nearest z=0; `echo_*` defaults explicitly to slice 0. Always choose the slice intentionally for stacks. `b_per_volume` and `row_per_volume` are indexed in acquired volume order.

## Masks and signal metrics

Masks are fixed in physical coordinates from the mean of low-b volumes of the centered, CHESS-off `test6_CHESS_off_stock` reference. They are reused for every scan and slice, resampled geometrically for PE64. This assumes that the cylindrical phantom did not move; `ref='self'` is available for a sensitivity check but should not replace fixed masks in primary comparisons. `geometry` fits the water annulus, the anatomical inner hole, and the displaced oil footprint separately. The measured displacement is +5.125 readout pixels; the carrier-derived prediction is +4.48 pixels. Their difference is a segmentation/geometry observation, not a measured chemical-shift calibration.

Water excludes a 2-reference-pixel (0.547 mm) band at the outside wall and the union of the inner tube and shifted oil footprint. Oil is the intersection of the shifted oil core and inner tube, with the same erosion. This removes the dark shift crescent and wall partial volume. Background excludes the outer object with an extra margin; the ghost mask uses object-aligned readout columns above/below it; the noise mask uses background corner regions outside both its PE and RO extents. `counts()` reports pixel counts. `loader_fixed_masks.png` shows these masks over the reference image.

| API | Definition |
| --- | --- |
| `roi_mean`, `roi_std` | Mean / sample SD inside a boolean 2D mask |
| `noise_sigma_corners(img)` | `sqrt(mean(magnitude**2)/2)` in four 12%-width corners, matching `b1_dam_map.noise_sigma` |
| `noise_sigma_mask(img,ms.noise)` | Same Rayleigh estimate in the fixed noise mask |
| `repeat_noise(img1,img2,mask)` | `SD(img1-img2,ddof=1)/sqrt(2)`; use matched b, direction, timing, RF and slice |
| `snr(img,mask,sigma)` | Mean ROI magnitude / supplied sigma |
| `ghost_ratio(img,ms)` | Mean ghost magnitude / mean water magnitude |
| `ghost_ratio(img,ms,True)` | `sqrt(max(mean(ghost**2)-mean(noise**2),0))/mean(water)` |
| `scan_metrics(tag,volume,slice)` | Water/oil means, corner/mask sigmas, SNR, both ghost measures, water CV and optional first-repeat noise |

Repeat differences also include temporal changes and spatially varying drift; they are repeatability estimates rather than pure receiver noise. Match complete diffusion rows before using repeat noise; equality of nominal b alone is insufficient. Corner noise may contain coherent ghosts/ringing; report its convention and avoid interpreting an SNR difference as proof of a pure RF gain. Water CV includes receive-field variation. Ghost estimates cannot distinguish ghosts from coherent ringing or other background signal.

## Echo amplitude and phase

`volume_nav` returns the unencoded leading volume echo train for nav1/2, or `None` for nav0. `include_extra=True` adds the leading extra nav2 row. `echo_envelope(...,kind='l2')` is the raw readout-line L2 norm; alternatives are magnitude-projection sum and the documented k-center sample. `normalize=True` divides by echo 1. The norm includes both water and oil; CHESS changes this mixed projection. Late echoes have lower SNR and should not be assigned the same evidential weight as early echoes.

`echo_phase_fit(tag,volume,slice,n_echoes=None)` fits inner-product phase relative to echo 1 for arbitrary ETL, using the existing calibrated fitting routine. Keys `s` and `h` are degrees per echo and odd/even alternation in degrees; `rms` is degrees. The model is `phase = intercept + s*(echo-1) + h*(-1)**echo`. `alias_s,alias_h` expose the equivalent ±180/±90-degree representation. `echo_phase_fit_scan` applies the established joint +z/-z alias selection, returning per-slice dictionaries with `rms_deg` and a verdict. Its center slice is labelled `reference`; compare center numeric values explicitly to the ±5-degree limits rather than treating that label as a pass. `n_echoes` can restrict an ETL32 fit, but must be declared when comparing results.

## Effective b and timing

`effective_b(tag, strict=True)` calls the current local `scanner/recon/effective_b.py` using the embedded PPR, per-row inherited timing, corresponding local stock/newrf PPL and RF libraries. It returns the source-model metadata, including per-volume `EffectiveBValue`, six-component `BMatrix` (`bxx,byy,bzz,bxy,bxz,byz`), `BMatrixEcho`, source/RF/protocol hashes and warnings. Logical axes are x=readout, y=phase encode, z=slice. Cached model results live under `runs/oct18_cache/effective_b/` and use the model's content-derived cache keys. Strict mode raises instead of accepting `nominal-fallback`; use `strict=False` only to diagnose a failure and report it.

The model represents the primary instantaneous-RF pathway at the echo containing k-space center, first imaging shot, with assumed RF latency and gradient delay. It is neither a measured gradient calibration nor a full mixed-pathway FSE model. Nominal b and effective b must remain separately labelled. No scanner-generated nominal-fallback sidecars are treated as effective b.

Duration is `(volumes*shots_per_volume + dummy_cycles)*TR`, with dummy cycles once per PPR; slices are collected within each TR. For nav1/2 `shots_per_volume=PE/ETL+1`; nav0 uses `PE/ETL`. This is source-flow time and excludes console setup, transfers and between-scan delays.

## Validation and caching

Run `python docs/data/oct18_validate.py` from the repository root. The recorded audit is `runs/oct18_loader_validation.json` plus its log. It covers all 48 acquired primaries, all contracts above, complete unique PE coverage, nonzero imaging lines, dimensions, timing-row inheritance, mode2 agreement with the independent `shot_navigator.split_mode2`, aborted-MRD rejection, fixed ROI existence/disjointness, and synthetic ramp/alternation recovery for ETL8/16/32. All 48 pre-existing image caches exactly matched a fresh raw split/reorder/FFT (maximum absolute error 0). The observed absence of zero lines proves stored data completeness; it does not alone prove that every line contains the intended physical encoding.

Image caches now contain a revision plus source filename, size, modification time and embedded-header SHA256. Unversioned caches are regenerated; writes are atomic to support concurrent analyses. The image path performs direct split/reorder/FFT and has no reconstruction-output side effects. Geometry JSON preserves the explicit mask fit and can be inspected independently.
