# Independent geometry, planning-row and timing review

Reviewed the integrated `docs/physical_scanner_experiments_2026-10-18.md`, both planning CSVs, the planning generator and the stock v1.84 source without modifying acquisition inputs or sequence source.

**Corrected defect verified.** The initial Tuesday planning CSV used three ±1000 components for a body diagonal. That fails the source b-value-mode direction check. The regenerated CSV now uses ±577 per diagonal component (rounded normalized vector ×1000). Every proposed row passes the source squared-norm acceptance interval [902500,1102500]. Axis rows have norm squared 1000000; diagonal rows have 998787. The integrated report now correctly distinguishes ±1000 axis weights from ±577 diagonal weights; no stale claim that all diagonal components are ±1000 remains.

| Planning artifact | Rows | b10 references | Signed directions | Unique orientations | Ideal tensor design rank |
|---|---:|---:|---:|---:|---:|
| Pilot | 16 | 4 | 6 | 3 | 3 |
| Conditional Tuesday | 32 | 4 | 14 | 7 | 6 |

Independently recomputed ranks from the supplied normalized directions using columns x²,y²,z²,2xy,2xz,2yz. Pilot axes cannot support a full ideal tensor fit. The Tuesday table is full rank but has limited angular sampling. These remain planning artifacts, not validated console PPRs.

**Timing verified.** Source flow pays four dummy TRs once per PPR; a slice batch shares a TR when it fits. For nav1, one average, time is [Nvol × (PE/ETL+1)+4] × TR. At TR2 s:

- Baseline ETL8 ledger: 76+44+76+552 = 748 s = **12:28**.
- Baseline ETL16 ledger: 76+44+44+296 = 460 s = **7:40**.
- Conditional eight-row PE64/ETL16 control: (8×5+4)×2 = 88 s = **1:28**.
- Totals including that control: **13:56** or **9:08**.
- Tuesday32 one pass: **18:16 / 9:44**, ETL8 / ETL16.
- Tuesday32 two passes in one PPR: **36:24 / 19:20**. Separate PPRs each pay startup again.

The source permits up to 512 diffusion-table rows and experiment-array sizes up to 32767, with total volumes an exact multiple of row count. A 32-row/64-volume repeated table satisfies this. Per-row Delta uses unsigned formatting to 65535 us and explicit signed unwrap; planned Delta30000/delta4000 us satisfies the source timing bounds.

**Geometry, cross-talk and stresses verified.** Integrated T5 ratios and stress tables match the independently executed `oct18_crosstalk_stress` outputs. The smallest tested gap meeting the 5% water-loss criterion is 1.8 mm, and this does not qualify the failing off-center phase/ghost behavior. Thin-only is 0.8-mm thickness at 2.8-mm pitch, hence a 2.0-mm gap; combined uses ±0.8/0-mm centers, zero nominal gap, ETL32/TE60/TR1300. All seven stress PPRs completed without missing lines. No intrinsic T1/T2 values are claimed. The integrated centered ETL8 animal pilot is clearly distinguished from the ETL16 phantom stress-control baseline, and off-center coverage remains conditional.

No remaining blocking defect found within this review scope. Acquisition clocks, animal behavior, physical gradient calibration and new console PPR playback are not established by these planning checks.
