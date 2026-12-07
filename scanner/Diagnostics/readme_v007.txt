Diagnostics_7T1H_v001


********************************************************************************************************
Diagnostics_7T1H_v002

pre_adj.ppl
- CreateBaseMatrix replaced with BaseMatrix for compatibility with Scan 8

pre_adj_pjd_2.ppl
- CreateBaseMatrix replaced with BaseMatrix for compatibility with Scan 8

pre_adj_pjd_2_2d_exp.ppl 
- CreateBaseMatrix replaced with BaseMatrix for compatibility with Scan 8


Todo:
-Remove the version number from the folder name for the sake of my sanity when updating versions.


********************************************************************************************************
Diagnostics_7T1H_v003

se.ppl error corrections
- line 599 hostrequest call had been commented out in error during some past fault finding.
- line 628 waittimer call had been commented out in error during some past fault finding.
One error, two locations: bargain.


********************************************************************************************************
Diagnostics_7T1H_v004

grad_imaging_cal.ppr added
-uses se.ppl with high bandwidth for image-based gradient amplitude calibration


********************************************************************************************************
Diagnostics_7T1H_v005

-folders renamed for more logical ordering based on staging procedures
-grad_test.ppr renamed to grad_tune.ppr

********************************************************************************************************
Diagnostics_7T1H_v006

-\99_SysUser_test\sysuser_test_v1.ppl added during staging of the Tromso 7T24 PET/MR (insert) system.


********************************************************************************************************
Diagnostics_v007

- Added \dev\ folder for work in progress protocols
- Moved \99_SysUser_test\  to \dev\, renamed to \dev\sysuser_test\
- Added \loopback\ to \dev\
- Added \signal_search\ to \dev\
- Moved \PS_SNR to \dev\preclinical_snr\

-Added two more 3 lobe and two more 5 lobe sinc pulses to RFopt.ppl. Pulses 11 to 14 are longer pulses. Added in the course of work on the Orbem permanent magnet system.




ToDo:
-pre_adj and variants don't control PDD. Also confirm PTS control.
-stability sequences probably don't control PDD. Also confirm PTS control.
-switch SE sequence to spoiled version, optimise parameters on (Hong Kong?) system.
-refine sysuser_test_v1.ppl. At present this test is massively redundant.