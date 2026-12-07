decimal
\ only forth also library definitions
\ lib-init
14     createlabels
\ PLATFORM: EVO
\ MR3031_PF1 FILE:c:\smis\seqlib\RFstd42.seq
\ MR3031_PF1 FILE:c:\smis\seqlib\opt90_a.seq
\ MR3031_PF1 FILE:c:\smis\seqlib\hypsec.seq
\ IMAGE SEQUENCE FILE:c:\smis\seqlib\g3040_15_fb.seq
\ IMAGE SEQUENCE FILE:c:\smis\seqlib\degauss_1.seq
VARIABLE NO_ECHOES
VARIABLE CURRENT_ECHO
VARIABLE NO_SLICES
VARIABLE CURRENT_SLICE
VARIABLE SLICE_INTERLEAVE
VARIABLE BATCH_SLICES 0 BATCH_SLICES !
VARIABLE BATCH_INTERLEAVE 1 BATCH_INTERLEAVE !
VARIABLE NO_AVERAGES
VARIABLE IMAGE_AV
VARIABLE NO_VIEWS
VARIABLE CURRENT_VIEW
VARIABLE ECHO_CNT
VARIABLE SAMPLE_PERIOD
VARIABLE NO_SAMPLES
VARIABLE NO_DISCARD
VARIABLE VIEW_BLOCK
VARIABLE VIEW_AV
VARIABLE VIEWS_PER_SEG
VARIABLE SLICE_BLOCK
VARIABLE SLICE_AV
VARIABLE PHASE_CYCLE
VARIABLE NO_ACQ
\ COMMON OBS_MOD_LEVEL 0 f
VARIABLE TEMP_MAC
VARIABLE GROUP_DELAY
VARIABLE TRMIN
VARIABLE CLOCK
VARIABLE TFILTER 373 TFILTER !
VARIABLE TREF
VARIABLE TIME
VARIABLE TR_EXTEND
VARIABLE TE_MS
VARIABLE TE_US
VARIABLE TE_MS_2
VARIABLE TE_US_2
VARIABLE RET
\ COMMON TR 2 f
\ COMMON TE 4 f
\ COMMON TE_EFF 6 f
\ COMMON REPORT_ON 8 f
2VARIABLE TACQ
2VARIABLE TEMPL1
2VARIABLE TEMPL2
2VARIABLE TEMPL3
2VARIABLE TEMPL4
2VARIABLE TEMPL5
2VARIABLE TR_MIN
\ COMMON T_GS_COMP a f
\ COMMON TCRUSH c f
VARIABLE ASYMM
VARIABLE RF_SP_ANGLE
VARIABLE DEG_90
VARIABLE DEG_117
VARIABLE RFSP_ON
2VARIABLE RF_INC
2VARIABLE RF_SP_TEMP
VARIABLE DEG_360
VARIABLE OVERHEAD
2VARIABLE PHASE_ANG
VARIABLE REMAINDER_PHASE
VARIABLE PHASE_CORRECTION
VARIABLE PHASE_CORRECTION_0
VARIABLE PHASE_CORRECTION_1
VARIABLE PHASE_CORRECTION_2
\ COMMON RF_ON e f
\ COMMON SUBJ_ANGLE_X 10 f
\ COMMON SUBJ_ANGLE_Y 12 f
\ COMMON SUBJ_ANGLE_Z 14 f
\ COMMON RFCAL 16 f
\ COMMON MHZ 18 f
\ COMMON KHZ 1a f
\ COMMON HZ 1c f
\ COMMON RX1MHZ 1e f
\ COMMON REC_FREQ 20 f
VARIABLE PULSE_BWDTH
VARIABLE SLICE_OFFSET
VARIABLE SLICE_OFF_FREQ
VARIABLE KHZ_NEW
VARIABLE HZ_NEW
VARIABLE KHZ_NEW2
VARIABLE HZ_NEW2
VARIABLE KHZ_NEW3
VARIABLE HZ_NEW3
2VARIABLE SLICE_FREQ_LONG
2VARIABLE READ_FREQ_LONG
\ COMMON GATING 22 f
\ COMMON CARDIAC_DEL 24 f
VARIABLE FLOW_COMP_ON
VARIABLE PE_FLOW
VARIABLE PE_FLOW_SEC
VARIABLE GR_FLOW
VARIABLE GS_FLOW
VARIABLE FLOW_MAT
\ COMMON P_SAT_SCALE 26 f
\ COMMON SAT_TCRUSH 28 f
\ COMMON SAT_GR_AMP 2a f
VARIABLE RFNUM_SAT
VARIABLE TSEL_SAT
VARIABLE SAT_PULSE_BWDTH
VARIABLE FOV_SAT_SLICE_FREQ
VARIABLE SAT_CRUSH_AMP
VARIABLE SATGS_ON
VARIABLE SAT_LIST
VARIABLE SAT_CHANNEL
VARIABLE GS_SAT
VARIABLE SAT_MAT
VARIABLE SAT_MAT_2
VARIABLE SAT_ORIENT
VARIABLE SAT_FOV_SCALE
\ COMMON P_SAT_MUL 2c f
2VARIABLE SAT_SLICE_FREQ_LONG
VARIABLE GRAD_SPOIL_ON
VARIABLE GRAD_SPOIL_AMP
VARIABLE SLICE_LIST
VARIABLE READ_LIST
VARIABLE PHASE_LIST
VARIABLE SCALE_READ_OFF
VARIABLE SCALE_PHASE_OFF
VARIABLE SCALE_SLICE_OFF
VARIABLE FOV_READ_FREQ
VARIABLE FOV_PHASE_DEG
VARIABLE FOV_SLICE_FREQ
VARIABLE NEW_SLICE_OFFSET
VARIABLE GP_INC
VARIABLE GP_VAR
VARIABLE DACMAX 32767 DACMAX !
VARIABLE GP_INIT_VAR_RESCALE
VARIABLE GS_VAR_RESCALE
VARIABLE OVERSAMPLE
VARIABLE OVERSAMPLE2
VARIABLE GR_OVERSAMPLE
VARIABLE GR_UNDERSAMPLE
VARIABLE GP_OVERSAMPLE
VARIABLE GP_UNDERSAMPLE
4 CREATE-ARRAY GRAD_VAR
4 CREATE-ARRAY GRAD_VAR_L
VARIABLE TRAMP
VARIABLE GP_INIT_VAR
VARIABLE GR_VAR
VARIABLE GR_VAR_S
VARIABLE GS_VAR
VARIABLE GR_COMP
VARIABLE GR_COMP_S
VARIABLE GS_COMP
VARIABLE GS_COMP_S
VARIABLE GR_CRUSH
VARIABLE GS_CRUSH
VARIABLE GP_CRUSH
2VARIABLE DACMAXLONG 0x7fff 0x0 DACMAXLONG 2!
\ COMMON GR_COMP_SCALE 2e f
\ COMMON GS_COMP_SCALE 30 f
\ COMMON GR_ON 32 f
\ COMMON GP_ON 34 f
\ COMMON GS_ON 36 f
VARIABLE PHASE_90
VARIABLE PHASE_180
VARIABLE TSEL90
VARIABLE TSEL180
\ COMMON P90_MUL 38 f
\ COMMON P180_MUL 3a f
VARIABLE WARMUP 20 WARMUP !
VARIABLE PHASE_RES 225 PHASE_RES !
VARIABLE RFNUM
VARIABLE PHASE_REC
16 CREATE-ARRAY RF_LENGTH
16 CREATE-ARRAY RF_BWDTH
16 CREATE-ARRAY RAD
16 CREATE-ARRAY RWT
16 CREATE-ARRAY RBD
\ COMMON P180_SCALE 3c f
\ COMMON ALPHA 3e f
VARIABLE POS_INDEX
64 CREATE-ARRAY FOV_READ_OFF
64 CREATE-ARRAY FOV_PHASE_OFF
64 CREATE-ARRAY FOV_SLICE_OFF
VARIABLE PHASE_VAR
64 CREATE-ARRAY S_ANGLE_VAR
64 CREATE-ARRAY P_ANGLE_VAR
64 CREATE-ARRAY R_ANGLE_VAR

VARIABLE MD_TDEL
VARIABLE MD_CLOCK
VARIABLE MD_ADDR
: MR3040_DELAY
MD_ADDR !
MD_CLOCK !
MD_TDEL !
MD_CLOCK @
   
10 noop
 >
IF
MD_TDEL @
10 noop
MD_CLOCK @
 */
MD_TDEL !
THEN
MD_TDEL @
   
 [ 56832 ,code 4095 ,code ]
 >
IF
BEGIN
0 noop
MD_ADDR @
1 noop
 [ 56832 ,code 4095 ,code ]
MR3040_OUTPUT
MD_TDEL @
   
 [ 56832 ,code 4095 ,code ]
 -
MD_TDEL !
MD_TDEL @
   
 [ 56832 ,code 4095 ,code ]
 > NOT
 UNTIL
THEN
0 noop
MD_ADDR @
1 noop
MD_TDEL @
MR3040_OUTPUT
 ;
VARIABLE TEMP_3040

VARIABLE CMT_MAT
VARIABLE CMT_S
VARIABLE CMT_P
VARIABLE CMT_R
VARIABLE CMT_I
: CREATEMATRIXTEST
CMT_R !
CMT_P !
CMT_S !
CMT_MAT !
CMT_MAT @
DACMAX @
CMT_S @
DACMAX @
CMT_P @
DACMAX @
CMT_R @
PHASE_VAR @
POS_INDEX @
2* S_ANGLE_VAR +
@
POS_INDEX @
2* P_ANGLE_VAR +
@
POS_INDEX @
2* R_ANGLE_VAR +
@
MR3040_CREATEMATRIX
CMT_I !
CMT_I @
IF
." Failed to create matrix = "
CMT_MAT @
 .
." , return code = "
CMT_I @
 .
 CR
THEN
CMT_I @
EXIT
 ;
VARIABLE RNDCNT
0 CREATE-ARRAY RND
 2027 ,
 716 ,
 233 ,
 1500 ,
 1700 ,
 1248 ,
 498 ,
 1778 ,
 202 ,
 55 ,
 1177 ,
 758 ,
 720 ,
 499 ,
 505 ,
 1306 ,
 1949 ,
 993 ,
 1324 ,
 651 ,
 1067 ,
 406 ,
 1009 ,
 145 ,
 1316 ,
 1939 ,
 326 ,
 1195 ,
 1667 ,
 1122 ,
 526 ,
 1718 ,
 1337 ,
 951 ,
 939 ,
 1288 ,
 710 ,
 912 ,
 1189 ,
 654 ,
 732 ,
 853 ,
 1857 ,
 1778 ,
 767 ,
 1273 ,
 1579 ,
 184 ,
 1063 ,
 23 ,
 781 ,
 348 ,
 1628 ,
 1813 ,
 1845 ,
 885 ,
 1625 ,
 1605 ,
 1588 ,
 725 ,
 1323 ,
 1279 ,
 634 ,
 1701 ,
 464 ,
 201 ,
 1019 ,
 1422 ,
 1240 ,
 623 ,
 204 ,
 972 ,
 1542 ,
 1322 ,
 1989 ,
 857 ,
 1007 ,
 1981 ,
 1313 ,
 1544 ,
 1434 ,
 1939 ,
 283 ,
 423 ,
 1566 ,
 1508 ,
 144 ,
 1564 ,
 584 ,
 1741 ,
 1950 ,
 1416 ,
 52 ,
 635 ,
 1610 ,
 1639 ,
 239 ,
 65 ,
 1814 ,
 1966 ,
 1050 ,
 956 ,
 1959 ,
 1772 ,
 1417 ,
 1014 ,
 871 ,
 107 ,
 1247 ,
 1152 ,
 29 ,
 332 ,
 1844 ,
 152 ,
 1173 ,
 941 ,
 689 ,
 65 ,
 318 ,
 1221 ,
 1071 ,
 1900 ,
 710 ,
 1287 ,
 1755 ,
 1813 ,
 1727 ,
 572 ,
 1493 ,
 96 ,
 342 ,
 952 ,

0 CONST-LIT PH_0
800 CONST-LIT PH_180
77 CONST-LIT GY_MAT
VARIABLE GS_RP
VARIABLE GR_DP
VARIABLE GP_DP
VARIABLE GP_ON_STORE
VARIABLE CCH1
VARIABLE GP_VAR_CALC
VARIABLE GP_VAR_CALC_RESCALE
VARIABLE GP_VAR_BLIP
VARIABLE NO_PTS_RECON
\ COMMON GP_COMP_SCALE 40 f
\ COMMON SLAB_ON 42 f
VARIABLE SLICE_LIST_RP
VARIABLE READ_LIST_DP
VARIABLE PHASE_LIST_DP
VARIABLE READ_LIST_EPI
VARIABLE PHASE_LIST_EPI
VARIABLE ZERO_LIST
VARIABLE BLIP_ON
VARIABLE SLICE_LIST_180
VARIABLE PHASE_LIST_EPI_SHORT
VARIABLE SCALE_BLIP_OFF
VARIABLE FOV_BLIP_FREQ
VARIABLE SLAB_OFFSET_FREQ
2VARIABLE BLIP_FREQ_LONG
\ COMMON SLAB_OFFSET 44 f
VARIABLE TPLAT
VARIABLE TPLAT_CLOCK
2VARIABLE TRAMP_EPIL
2VARIABLE MIN_PRE
2VARIABLE MIN_POST
2VARIABLE TRUE_HALF_TE_US
\ COMMON PSD 46 f
2VARIABLE SAMPLE_PERIOD_L
VARIABLE NO_SWITCHES
VARIABLE NO_SWITCHES_2
VARIABLE EXPT
VARIABLE NO_EXPERIMENTS
VARIABLE NO_PTS_SWITCH
VARIABLE CRUSH_TIME
VARIABLE GRAD_AMP_SPOIL
VARIABLE GRAD_AMP_PH
VARIABLE GRAD_AMP_SL_PH
VARIABLE GY_SLICE
VARIABLE TE_EXTEND
VARIABLE ASPECT_RATIO
VARIABLE SLAB_THICKNESS
VARIABLE SP_GRAD_AMPR
VARIABLE SP_GRAD_AMPP
VARIABLE SP_GRAD_AMPS
VARIABLE TEMP
2VARIABLE MIN_TE
VARIABLE NAV_ON
VARIABLE DISAQU_CNT
VARIABLE NO_DISAQU
VARIABLE B_MAX
VARIABLE NO_B_STEPS
VARIABLE B_INC
VARIABLE MAX_DIFF_GRAD
VARIABLE MAX_DIFF_GRAD_PC
VARIABLE DIFF_GRAD
VARIABLE B_STEP_CNT
VARIABLE DIFF_LIST
VARIABLE DIFF_LIST2
VARIABLE DIFF_DIR_CNT
VARIABLE DIFF_SLICE
VARIABLE DIFF_READ
VARIABLE DIFF_PHASE
VARIABLE DIFF_SLICE1
VARIABLE DIFF_READ1
VARIABLE DIFF_PHASE1
VARIABLE DIFF_TRAMP
VARIABLE DIFF_CLOCK
2VARIABLE B_DIFF_SLICE
2VARIABLE B_DIFF_READ
2VARIABLE B_DIFF_PHASE
2VARIABLE GMAX
VARIABLE SM_DELTA
VARIABLE BIG_DELTA
VARIABLE BIG_DELTA_MULT
2VARIABLE BIG_DELTA_MIN
2VARIABLE BIG_DELTA_MAX_4_GIVEN_TE
2VARIABLE BIG_DELTAL
\ COMMON SLICE_CLUSTERING_ON 48 f
2VARIABLE SPACE_PRE
2VARIABLE SPACE_POST
2VARIABLE EXTRA_TE
2VARIABLE EXTRA_TE2
2VARIABLE EXTRA_DELTA
2VARIABLE EXTRA_TE_US
2VARIABLE EXTRA_TE2_US
2VARIABLE EXTRA_DELTA_US
2VARIABLE EXTRA_DELTA2_US
VARIABLE NO_DIFF_DIR
2VARIABLE REC_SEL
VARIABLE FOVF
VARIABLE GP_CNT
VARIABLE GR_VAR_FB
VARIABLE TRAMP_FB
VARIABLE CHESS_LIST
VARIABLE CHESS_LIST_NEG
\ COMMON TCRUSH_CHESS 4a f
\ COMMON T_CHESS 4c f
\ COMMON GS_CHESS_AMP 4e f
\ COMMON CHEM_SHIFT_FREQ 50 f
\ COMMON CHESS_ON 52 f
\ COMMON CHESS_MUL 54 f
VARIABLE DW_SCH
\ COMMON TFBPLAT 56 f
\ COMMON BLIP_COR 58 f
VARIABLE KERNEL_OFFSET
VARIABLE NO_SWITCHES_EFF
256 CREATE-ARRAY B_GRADS_ARRAY
256 CREATE-ARRAY B_STEPS_ARRAY
VARIABLE GP_VAR_MU_COR
VARIABLE LINE_TIME
VARIABLE DELAY_LINE
20 CREATE-ARRAY GP_COMP_MS
20 CREATE-ARRAY PSD_MS
\ COMMON PSD2 5a f
VARIABLE TRAMB_FB_SCALE
VARIABLE SLICE_BATCH_START
VARIABLE START_BLIP_FB
VARIABLE NO_SHOTS_FB
VARIABLE CNT
VARIABLE NO_SWITCHES_TOTAL
VARIABLE DIFF_COMP
\ COMMON GRADIENT_ECHO 5c f
\ COMMON GR_VAR_1 5e f
VARIABLE ISSINGLEECHO
6 CREATE-ARRAY PB_ON
6 CREATE-ARRAY PB_OFFSET
6 CREATE-ARRAY PB_THK
0 CREATE-ARRAY PB_CHANNEL
 32 ,
 32 ,
 2 ,
 2 ,
 512 ,
 512 ,

6 CREATE-ARRAY PB_FREQ
6 CREATE-ARRAY PB_KHZ
6 CREATE-ARRAY PB_HZ
6 CREATE-ARRAY PB_GS_SAT
VARIABLE PB_INDEX
VARIABLE SAT_OFFSET
VARIABLE NO_PB
VARIABLE FOV_PHASE_OFF_SAT
VARIABLE FOV_READ_OFF_SAT
VARIABLE IM_FOV
\ COMMON SAT_ON 60 f
\ COMMON INTER_PB_DELAY 62 f
\ COMMON P_SAT_MUL_1 64 f
2VARIABLE GRAD_VARL
VARIABLE VALIDATE
VARIABLE ACQTRAIN
VARIABLE NO_SEGMENTS
VARIABLE CURRENT_SEGMENT
VARIABLE CHANNEL1
VARIABLE MAT1
VARIABLE BUFFER1
\ COMMON BP_GR_AMP 66 f
VARIABLE PSD1
\ COMMON DIFF_ON 68 f
\ COMMON BP_DIFF_ON 6a f
VARIABLE SM_DELTA1
2VARIABLE TE_US_LONG
\ COMMON PSD_SHIFT 6c f
1024 CREATE-ARRAY DIFF_GRAD_DIR
\ COMMON PHCOR 6e f
\ COMMON DIFF_TCRUSH 70 f
\ COMMON TCRUSH1 72 f
\ COMMON RAMP_SAMPLES 74 f
\ COMMON TX1 76 f
\ COMMON TX2 78 f
\ COMMON TY1 7a f
\ COMMON TY2 7c f
\ COMMON TZ1 7e f
\ COMMON TZ2 80 f
\ COMMON GDX 82 f
\ COMMON GDY 84 f
\ COMMON GDZ 86 f
\ COMMON GROR 88 f
\ COMMON GD_NO_SAMPLES 8a f
\ COMMON RFDELAY 8c f
\ COMMON RFGATE_DELAY 8e f
2VARIABLE TE_DELAY_GRADIENT_ECHO
\ COMMON TE_GRADIENT_ECHO_EXTRA_US 90 f
VARIABLE READ_LIST_EPI_NAV
\ COMMON TREF_S 92 f
\ COMMON TREF_P 94 f
\ COMMON TREF_R 96 f
\ COMMON NO_SAMPLES_EPI3NAV 98 f
\ COMMON FREQ_STEP 9a f
2VARIABLE TR_EXTEND_US
\ COMMON SHORT_BLIP 9c f
VARIABLE NO_NAVS
67 CREATE-ARRAY NAV_IND
\ COMMON DO_NAV 9e f
\ COMMON DIFF_ON_STORE a0 f
\ COMMON NAV_CNT a2 f
\ COMMON SM_DELTA14 a4 f
6 CREATE-ARRAY KSPACE_CORR_FACTORS
6 CREATE-ARRAY FOV_SCALE_FACTORS
VARIABLE GP_VAR_BLIP1
\ COMMON READ_AV a6 f
\ COMMON GR_ON_STORE a8 f
\ COMMON READ_INTERLEAVE_ON aa f
\ COMMON BALANCED_CHESS_CRUSH ac f
\ COMMON GRAD_SPOIL_POST ae f
\ COMMON DIFF_GRAD_SCALE b0 f
\ COMMON USE_PDD b2 f
\ COMMON PDD_TX_MASK b4 f
\ COMMON PDD_RX_MASK b6 f
\ COMMON PTS_MASK b8 f
\ COMMON PHASE_SHIFT_ON ba f
VARIABLE EXPERIMENT_DELAY
VARIABLE MTC_LIST
\ COMMON MTC_ON bc f
\ COMMON NO_CEST_PULSES be f
\ COMMON INTER_CEST_DELAY c0 f
\ COMMON POST_CEST_DELAY c2 f
VARIABLE CEST_COUNT
VARIABLE INTER_CEST_CAL
VARIABLE INTER_CEST_CAL_MIN
VARIABLE MTC_RFNUM
VARIABLE MTC_GAUSSIAN
VARIABLE MTC_FREQ_MAX
VARIABLE MTC_FREQ_STEP
2VARIABLE TSELMTCL
\ COMMON MTC_AMP1 c4 f
\ COMMON TSELMTC_MS c6 f
\ COMMON MTC_TCRUSH c8 f
\ COMMON MTC_GR_AMP ca f
\ COMMON MTC_FREQ cc f
\ COMMON MTC_MUL ce f
VARIABLE MTC_ARRAY_ON
200 CREATE-ARRAY MTC_FREQ_ARRAY
VARIABLE OTHER_CHANNEL
VARIABLE SIMULATOR_CHECK
VARIABLE DIFF_COUNTER 0 DIFF_COUNTER !
VARIABLE BVAL_COUNTER 0 BVAL_COUNTER !
36 CREATE-ARRAY DIFF_BVECS
FVARIABLE FTEMP1
VARIABLE SM_DELTA_MS
FVARIABLE FTRAMP
FVARIABLE FSM_DELTA
FVARIABLE FBIG_DELTA
: MAIN STREAMON DECIMAL
[ 56832 ,code 178 ,code ] 15 far@
   
0 noop
 >
IF
[ 56832 ,code 182 ,code ] 15 far@
USEROUT
THEN
0 noop
DIFF_COMP !
1 noop
NO_DIFF_DIR !
NAV_ON @
   
0 noop
 >
   
NO_EXPERIMENTS @
   
2 noop
 <
 &&
IF
." Navigator needs >1 experiments"
 CR
                                      XGOTO 0
THEN
NO_EXPERIMENTS @
   
NAV_ON @
   
NO_NAVS @
 [ 45207 ,code 48662 ,code ] swapdrop
 -
   
NO_B_STEPS @
   
NO_DIFF_DIR @
 [ 45207 ,code 48662 ,code ] swapdrop
 <
IF
." Increase no expts to accomodate "
NO_NAVS @
 .
."  navs and ("
NO_B_STEPS @
 .
." bvals * "
NO_DIFF_DIR @
 .
." dirs)"
 CR
                                      XGOTO 0
THEN
NO_EXPERIMENTS @
   
[ 56832 ,code 170 ,code ] 15 far@
   
1 noop
 +
 /
   
NAV_ON @
   
NO_NAVS @
 [ 45207 ,code 48662 ,code ] swapdrop
 -
   
NO_B_STEPS @
   
NO_DIFF_DIR @
 [ 45207 ,code 48662 ,code ] swapdrop
 n/rem
   
0 noop
 !=
IF
NO_SLICES @
   
NAV_ON @
 [ 45207 ,code 48662 ,code ] swapdrop
   
NO_NAVS @
 [ 45207 ,code 48662 ,code ] swapdrop
TEMP !
." No expts should be divisible by no of b-steps ("
NO_B_STEPS @
 .
." ) * no directions ("
NO_DIFF_DIR @
 .
." )"
 CR
                                      XGOTO 0
THEN
BATCH_SLICES @
   
0 noop
 =
IF
NO_SLICES @
BATCH_SLICES !
THEN
NO_SLICES @
   
BATCH_SLICES @
 n/rem
   
0 noop
 !=
IF
." No of slices should be an integer number of batch size"
 CR
                                      XGOTO 0
THEN
0 noop
2* GRAD_VAR +
@
   
0 noop
 <
IF
 [ 56832 ,code 0 ,code 56832 ,code 1 ,code  ]
   
0 noop
2* GRAD_VAR +
@
S>D
 D+
GRAD_VARL 2!
 ELSE
0 noop
2* GRAD_VAR +
@
S>D
GRAD_VARL 2!
THEN
NO_SWITCHES @
   
NO_VIEWS @
 n/rem
   
0 noop
 !=
IF
." Number of switches / Number of views must be an integer "
 CR
                                      XGOTO 0
THEN
NO_SWITCHES @
   
NO_SHOTS_FB @
 +
NO_SWITCHES_TOTAL !
VIEWS_PER_SEG @
   
0 noop
 =
IF
NO_VIEWS @
VIEWS_PER_SEG !
THEN
NO_VIEWS @
   
VIEWS_PER_SEG @
 n/rem
   
0 noop
 !=
IF
." Number of views / views per segment must be an integer "
 CR
                                      XGOTO 0
THEN
NO_VIEWS @
   
VIEWS_PER_SEG @
 /
NO_SEGMENTS !
NO_SEGMENTS @
   
0 noop
 =
IF
." No of views can not be smaller than echo train length (no segments = 0)"
 CR
                                      XGOTO 0
THEN
NO_SEGMENTS @
   
NO_SWITCHES @
 =
ISSINGLEECHO !
[ 56832 ,code 8 ,code ] 15 far@
IF
." Single echo = "
ISSINGLEECHO @
 .
 CR
THEN
NO_SEGMENTS @
   
20 noop
 >
   
ISSINGLEECHO @
 h0=
 &&
IF
." gp_comp_ms length is only "
20 noop
 .
." , extra elements will be zeroed!"
 CR
THEN
ACQTRAIN @
   
1 noop
 =
   
NO_SWITCHES_TOTAL @
   
NO_SEGMENTS @
 /
   
VIEWS_PER_SEG @
 !=
 &&
IF
." views_per_seg should be equal to no_switches_total/no_segments"
 CR
."  (no_segments="
NO_SEGMENTS @
 .
." )"
 CR
                                      XGOTO 0
THEN
TRAMP @
TRAMP_FB !
 [ 56832 ,code 3000 ,code ]
CRUSH_TIME !
PHASE_CYCLE @
   
2 noop
 =
IF
NO_AVERAGES @
   
1 noop
 AND
   
0 noop
 !=
IF
 CR
." No averages is not a multiple of 2"
                                      XGOTO 0
THEN
THEN
 [ 56832 ,code 6688 ,code ]
1 noop
2* RAD +
!
20 noop
1 noop
2* RWT +
!
 [ 56832 ,code -240 ,code ]
1 noop
2* RBD +
!
 [ 56832 ,code 1332 ,code ]
1 noop
2* RF_LENGTH +
!
 [ 56832 ,code 3000 ,code ]
1 noop
2* RF_BWDTH +
!
 [ 56832 ,code 5352 ,code ]
2 noop
2* RAD +
!
 [ 56832 ,code 40 ,code ]
2 noop
2* RWT +
!
 [ 56832 ,code -240 ,code ]
2 noop
2* RBD +
!
 [ 56832 ,code 2664 ,code ]
2 noop
2* RF_LENGTH +
!
 [ 56832 ,code 1500 ,code ]
2 noop
2* RF_BWDTH +
!
 [ 56832 ,code 4016 ,code ]
3 noop
2* RAD +
!
 [ 56832 ,code 80 ,code ]
3 noop
2* RWT +
!
 [ 56832 ,code -240 ,code ]
3 noop
2* RBD +
!
 [ 56832 ,code 5328 ,code ]
3 noop
2* RF_LENGTH +
!
 [ 56832 ,code 750 ,code ]
3 noop
2* RF_BWDTH +
!
 [ 56832 ,code 8024 ,code ]
4 noop
2* RAD +
!
20 noop
4 noop
2* RWT +
!
 [ 56832 ,code -240 ,code ]
4 noop
2* RBD +
!
 [ 56832 ,code 2000 ,code ]
4 noop
2* RF_LENGTH +
!
 [ 56832 ,code 3000 ,code ]
4 noop
2* RF_BWDTH +
!
 [ 56832 ,code 2016 ,code ]
5 noop
2* RAD +
!
 [ 56832 ,code 40 ,code ]
5 noop
2* RWT +
!
 [ 56832 ,code -240 ,code ]
5 noop
2* RBD +
!
 [ 56832 ,code 4000 ,code ]
5 noop
2* RF_LENGTH +
!
 [ 56832 ,code 1500 ,code ]
5 noop
2* RF_BWDTH +
!
16 noop
6 noop
2* RAD +
!
 [ 56832 ,code 80 ,code ]
6 noop
2* RWT +
!
 [ 56832 ,code -240 ,code ]
6 noop
2* RBD +
!
 [ 56832 ,code 8000 ,code ]
6 noop
2* RF_LENGTH +
!
 [ 56832 ,code 750 ,code ]
6 noop
2* RF_BWDTH +
!
 [ 56832 ,code 11024 ,code ]
7 noop
2* RAD +
!
20 noop
7 noop
2* RWT +
!
 [ 56832 ,code -240 ,code ]
7 noop
2* RBD +
!
 [ 56832 ,code 666 ,code ]
7 noop
2* RF_LENGTH +
!
 [ 56832 ,code 6000 ,code ]
7 noop
2* RF_BWDTH +
!
 [ 56832 ,code 11688 ,code ]
8 noop
2* RAD +
!
20 noop
8 noop
2* RWT +
!
 [ 56832 ,code -240 ,code ]
8 noop
2* RBD +
!
 [ 56832 ,code 1000 ,code ]
8 noop
2* RF_LENGTH +
!
 [ 56832 ,code 4000 ,code ]
8 noop
2* RF_BWDTH +
!
 [ 56832 ,code 13688 ,code ]
9 noop
2* RAD +
!
 [ 56832 ,code 200 ,code ]
9 noop
2* RWT +
!
 [ 56832 ,code -240 ,code ]
9 noop
2* RBD +
!
 [ 56832 ,code 10000 ,code ]
9 noop
2* RF_LENGTH +
!
 [ 56832 ,code 1500 ,code ]
9 noop
2* RF_BWDTH +
!
 [ 56832 ,code 14688 ,code ]
10 noop
2* RAD +
!
 [ 56832 ,code 160 ,code ]
10 noop
2* RWT +
!
 [ 56832 ,code -240 ,code ]
10 noop
2* RBD +
!
 [ 56832 ,code 8000 ,code ]
10 noop
2* RF_LENGTH +
!
 [ 56832 ,code 1875 ,code ]
10 noop
2* RF_BWDTH +
!
 [ 56832 ,code 15688 ,code ]
11 noop
2* RAD +
!
 [ 56832 ,code 100 ,code ]
11 noop
2* RWT +
!
 [ 56832 ,code -240 ,code ]
11 noop
2* RBD +
!
 [ 56832 ,code 5000 ,code ]
11 noop
2* RF_LENGTH +
!
 [ 56832 ,code 3000 ,code ]
11 noop
2* RF_BWDTH +
!
 [ 56832 ,code 16688 ,code ]
12 noop
2* RAD +
!
 [ 56832 ,code 80 ,code ]
12 noop
2* RWT +
!
 [ 56832 ,code -240 ,code ]
12 noop
2* RBD +
!
 [ 56832 ,code 4000 ,code ]
12 noop
2* RF_LENGTH +
!
 [ 56832 ,code 3750 ,code ]
12 noop
2* RF_BWDTH +
!
 [ 56832 ,code 17688 ,code ]
13 noop
2* RAD +
!
 [ 56832 ,code 40 ,code ]
13 noop
2* RWT +
!
 [ 56832 ,code -240 ,code ]
13 noop
2* RBD +
!
 [ 56832 ,code 2000 ,code ]
13 noop
2* RF_LENGTH +
!
 [ 56832 ,code 7500 ,code ]
13 noop
2* RF_BWDTH +
!
0 noop
WARMUP !
NO_DISCARD @
DISCARD
1 noop
PHASE_INCREMENT
 [ 56832 ,code 0 ,code 56832 ,code 0 ,code  ]
RF_INC 2!
0 noop
RF_SP_ANGLE !
 [ 56832 ,code 90 ,code ]
 [ 56832 ,code 1000 ,code ]
PHASE_RES @
 */
DEG_90 !
 [ 56832 ,code 117 ,code ]
 [ 56832 ,code 1000 ,code ]
PHASE_RES @
 */
DEG_117 !
 [ 56832 ,code 360 ,code ]
 [ 56832 ,code 1000 ,code ]
PHASE_RES @
 */
DEG_360 !
0 noop
RNDCNT !
SAMPLE_PERIOD @
INTTOLONG
SAMPLE_PERIOD_L 2!
TRAMP @
S>D
TRAMP_EPIL 2!
SAMPLE_PERIOD_L q2@
   
NO_PTS_SWITCH @
INTTOLONG
 D*
   
10 noop
S>D
 D/
TEMPL1 2!
TEMPL1 q2@
DROP
TPLAT !
SAMPLE_PERIOD @
ACQPAD
   
10 noop
 /
TFILTER !
[ 56832 ,code 8 ,code ] 15 far@
IF
." no_samples correction:"
 CR
." tfilter="
TFILTER @
 .
." , sample_period="
SAMPLE_PERIOD @
 .
." , (10*tfilter)/sample_period="
10 noop
   
TFILTER @
 [ 45207 ,code 48662 ,code ] swapdrop
   
SAMPLE_PERIOD @
 /
 .
 CR
THEN
10 noop
   
TFILTER @
 [ 45207 ,code 48662 ,code ] swapdrop
   
SAMPLE_PERIOD @
 /
[ 56832 ,code 138 ,code ] 15 far!
NO_SWITCHES_TOTAL @
   
2 noop
 /
NO_SWITCHES_2 !
10 noop
   
TRAMP @
 [ 45207 ,code 48662 ,code ] swapdrop
INTTOLONG
   
SAMPLE_PERIOD @
S>D
 D/
TEMPL1 2!
10 noop
   
TRAMP_FB @
 [ 45207 ,code 48662 ,code ] swapdrop
INTTOLONG
   
SAMPLE_PERIOD @
S>D
 D/
TEMPL2 2!
10 noop
   
[ 56832 ,code 86 ,code ] 15 far@
 [ 45207 ,code 48662 ,code ] swapdrop
INTTOLONG
   
SAMPLE_PERIOD @
S>D
 D/
TEMPL3 2!
NO_PTS_SWITCH @
INTTOLONG
   
NO_SWITCHES_TOTAL @
INTTOLONG
 D*
   
2 noop
S>D
TEMPL1 q2@
 D*
   
NO_SWITCHES_TOTAL @
INTTOLONG
 D*
 D+
TEMPL4 2!
TEMPL4 q2@
   
NO_SEGMENTS @
S>D
 D/
TEMPL4 2!
TEMPL4 q2@
   
NO_SAMPLES @
S>D
 D!=
   
ACQTRAIN @
   
0 noop
 =
 &&
   
ISSINGLEECHO @
 h0=
 &&
IF
." Wrong number of samples - should be set to "
TEMPL4 q2@
 D.
 CR
                                      XGOTO 0
THEN
RFNUM @
2* RF_LENGTH +
@
TSEL90 !
TSEL90 @
TSEL180 !
[ 56832 ,code 92 ,code ] 15 far@
IF
RFNUM @
2* RF_BWDTH +
@
PULSE_BWDTH !
 ELSE
 [ 56832 ,code 71 ,code 56832 ,code 0 ,code  ]
   
RFNUM @
2* RF_BWDTH +
@
S>D
 D*
   
 [ 56832 ,code 100 ,code 56832 ,code 0 ,code  ]
 D/
TEMPL1 2!
TEMPL1 q2@
DROP
PULSE_BWDTH !
THEN
1 noop
   
TREF @
 [ 45207 ,code 48662 ,code ] swapdrop
[ 56832 ,code 146 ,code ] 15 far!
TREF @
[ 56832 ,code 148 ,code ] 15 far!
TREF @
   
1 noop
 /
[ 56832 ,code 150 ,code ] 15 far!
RFNUM_SAT @
2* RF_LENGTH +
@
TSEL_SAT !
RFNUM_SAT @
2* RF_BWDTH +
@
SAT_PULSE_BWDTH !
[ 56832 ,code 198 ,code ] 15 far@
INTTOLONG
   
 [ 56832 ,code 1000 ,code 56832 ,code 0 ,code  ]
 D*
TSELMTCL 2!
17 noop
MTC_RFNUM !
[ 56832 ,code 198 ,code ] 15 far@
   
10 noop
 [ 45207 ,code 48662 ,code ] swapdrop
MTC_RFNUM @
2* RWT +
!
3 noop
   
OVERSAMPLE @
 +
GR_OVERSAMPLE !
3 noop
   
OVERSAMPLE @
 -
GR_UNDERSAMPLE !
NO_SWITCHES @
   
KERNEL_OFFSET @
 +
NO_SWITCHES_EFF !
NO_SWITCHES_EFF @
   
2 noop
 /
   
KERNEL_OFFSET @
 -
TEMP !
TEMP @
   
0 noop
 <
IF
." Kernel can not be negative!"
 CR
." More than half of the K-space must be acquired"
 CR
                                      XGOTO 0
THEN
TEMP @
 0-
RET !
[ 56832 ,code 8 ,code ] 15 far@
   
KERNEL_OFFSET @
   
0 noop
 !=
 &&
IF
." Kernel size for recon is "
TEMP @
 .
 CR
THEN
NO_EXPERIMENTS @
   
NO_B_STEPS @
 <
IF
." Number of expts must be = no_b_steps"
 CR
." Set the Experiment Array Size to "
NO_B_STEPS @
 .
."  "
 CR
                                      XGOTO 0
THEN
 [ 56832 ,code 4000 ,code ]
GR_OVERSAMPLE @
GR_UNDERSAMPLE @
 */
SCALE_READ_OFF !
 [ 56832 ,code 4000 ,code ]
SCALE_PHASE_OFF !
 [ 56832 ,code 4000 ,code ]
SCALE_BLIP_OFF !
 [ 56832 ,code 400 ,code ]
SCALE_SLICE_OFF !
GP_INIT_VAR @
INTTOLONG
   
 [ 56832 ,code 8 ,code 56832 ,code 0 ,code  ]
 D*
   
FOVF @
S>D
 D/
   
NO_VIEWS @
INTTOLONG
 D/
TEMPL1 2!
TEMPL1 q2@
   
 [ 56832 ,code 250 ,code 56832 ,code 0 ,code  ]
 D*
TEMPL1 2!
TEMPL1 q2@
   
[ 56832 ,code 148 ,code ] 15 far@
   
TRAMP @
 +
INTTOLONG
 D/
TEMPL1 2!
2 noop
S>D
TEMPL1 q2@
 D*
DROP
GP_INC !
TEMPL1 q2@
   
NO_SWITCHES_EFF @
S>D
 D*
TEMPL1 2!
DACMAXLONG q2@
   
TEMPL1 q2@
 D+
DROP
RET !
RET @
   
0 noop
 <
IF
." FOV too small in PE dir"
                                      XGOTO 0
THEN
TEMPL1 q2@
DROP
GP_INIT_VAR_RESCALE !
2 noop
   
TRAMP @
 [ 45207 ,code 48662 ,code ] swapdrop
   
TPLAT @
 +
S>D
TEMPL1 2!
TEMPL1 q2@
   
 [ 56832 ,code -32768 ,code 56832 ,code 0 ,code  ]
 D>
IF
." Overflow problem ! max line time = "
TEMPL1 q2@
 D.
."  "
 CR
                                      XGOTO 0
THEN
TEMPL1 q2@
   
NO_SEGMENTS @
S>D
 D/
DROP
LINE_TIME !
ACQTRAIN @
   
0 noop
 =
IF
NO_SAMPLES @
   
NO_DISCARD @
 +
INTTOLONG
   
SAMPLE_PERIOD_L q2@
 D*
   
10 noop
S>D
 D/
TACQ 2!
 ELSE
ISSINGLEECHO @
 h0=
IF
TEMPL1 q2@
   
NO_SWITCHES @
S>D
 D*
   
NO_SEGMENTS @
S>D
 D/
TACQ 2!
 ELSE
TEMPL1 q2@
TACQ 2!
THEN
THEN
BLIP_ON @
   
1 noop
 =
IF
2 noop
   
GP_INIT_VAR_RESCALE @
[ 56832 ,code 148 ,code ] 15 far@
   
TRAMP @
 +
NO_SWITCHES @
   
1 noop
 -
   
TRAMP @
 [ 45207 ,code 48662 ,code ] swapdrop
 */
 [ 45207 ,code 48662 ,code ] swapdrop
GP_VAR_BLIP !
THEN
BLIP_ON @
   
0 noop
 =
IF
GP_INIT_VAR_RESCALE @
INTTOLONG
TEMPL1 2!
[ 56832 ,code 148 ,code ] 15 far@
   
TRAMP @
 +
S>D
TEMPL2 2!
TACQ q2@
   
 [ 56832 ,code 2 ,code 56832 ,code 0 ,code  ]
 D/
   
TRAMP @
INTTOLONG
 D+
TEMPL3 2!
TEMPL1 q2@
   
TEMPL2 q2@
 D*
   
TEMPL3 q2@
 D/
TEMPL1 2!
TEMPL1 q2@
DROP
GP_VAR_BLIP !
THEN
GP_VAR_BLIP @
   
NO_SEGMENTS @
 [ 45207 ,code 48662 ,code ] swapdrop
GP_VAR_BLIP !
[ 56832 ,code 156 ,code ] 15 far@
   
1 noop
 =
IF
TRAMP_FB @
RET !
 ELSE
TRAMP_FB @
   
[ 56832 ,code 86 ,code ] 15 far@
 +
RET !
THEN
GP_VAR_BLIP @
RET @
[ 56832 ,code 148 ,code ] 15 far@
   
TRAMP @
 +
 */
   
NO_SEGMENTS @
 /
GP_VAR_MU_COR !
ISSINGLEECHO @
IF
GP_INC @
GP_VAR_MU_COR !
THEN
GS_VAR @
S>D
TEMPL1 2!
TEMPL1 q2@
   
PULSE_BWDTH @
S>D
 D*
TEMPL1 2!
TEMPL1 q2@
   
 [ 56832 ,code 1070 ,code 56832 ,code 0 ,code  ]
 D/
TEMPL1 2!
DACMAXLONG q2@
   
TEMPL1 q2@
 D+
DROP
RET !
RET @
   
0 noop
 <
IF
." Slice thickness is too small for selected pulse"
                                      XGOTO 0
THEN
TEMPL1 q2@
DROP
GS_VAR_RESCALE !
RFNUM @
2* RF_BWDTH +
@
   
SLAB_THICKNESS @
 /
GY_SLICE !
GY_SLICE @
 [ 56832 ,code -32767 ,code ]
0 noop
2* GRAD_VAR +
@
 */
GY_SLICE !
RFNUM @
2* RF_BWDTH +
@
[ 56832 ,code 68 ,code ] 15 far@
SLAB_THICKNESS @
 */
SLAB_OFFSET_FREQ !
GR_VAR @
TPLAT @
   
2 noop
 /
   
TRAMP @
   
2 noop
 /
 +
[ 56832 ,code 150 ,code ] 15 far@
   
TRAMP @
 +
 */
GR_COMP !
GR_UNDERSAMPLE @
S>D
TEMPL2 2!
GR_OVERSAMPLE @
S>D
TEMPL3 2!
GR_COMP @
S>D
TEMPL2 q2@
 D*
   
TEMPL3 q2@
 D/
TEMPL4 2!
DACMAXLONG q2@
   
TEMPL4 q2@
 D+
DROP
RET !
RET @
   
0 noop
 <
IF
." FOV too small for read comp"
 CR
                                      XGOTO 0
THEN
TEMPL4 q2@
DROP
GR_COMP !
TSEL90 @
   
TRAMP @
 +
   
2 noop
 /
S>D
TEMPL1 2!
[ 56832 ,code 146 ,code ] 15 far@
   
TRAMP @
 +
S>D
TEMPL2 2!
[ 56832 ,code 66 ,code ] 15 far@
   
1 noop
 =
IF
GY_SLICE @
S>D
TEMPL1 q2@
 D*
   
TEMPL2 q2@
 D/
TEMPL1 2!
THEN
[ 56832 ,code 66 ,code ] 15 far@
   
0 noop
 =
IF
GS_VAR_RESCALE @
S>D
TEMPL1 q2@
 D*
   
TEMPL2 q2@
 D/
TEMPL1 2!
THEN
DACMAXLONG q2@
   
TEMPL1 q2@
 D+
DROP
RET !
RET @
   
0 noop
 <
IF
." Slice refocus. lobe is excessive"
 CR
." Decrease bw or select longer pulse"
 CR
                                      XGOTO 0
THEN
TEMPL1 q2@
DROP
GS_COMP !
DIFF_TRAMP @
   
5 noop
 /
DIFF_CLOCK !
DIFF_TRAMP @
   
5 noop
 n/rem
S>D
TEMPL1 2!
TEMPL1 q2@
   
0 noop
S>D
 D>
IF
." Diffusion ramp time must be a multiple of 5us"
 CR
                                      XGOTO 0
THEN
VALIDATE @
   
1 noop
 =
IF
                                      XGOTO 1
THEN
0 noop
NO_PB !
[ 56832 ,code 96 ,code ] 15 far@
   
1 noop
 =
IF
0 noop
PB_INDEX !
BEGIN
NO_PB @
   
PB_INDEX @
2* PB_ON +
@
 +
NO_PB !
PB_INDEX @
2* PB_ON +
@
   
0 noop
 >
IF
PB_INDEX @
2* PB_THK +
@
SAT_FOV_SCALE !
PB_INDEX @
2* PB_OFFSET +
@
SAT_OFFSET !
PB_INDEX @
2* PB_CHANNEL +
@
SAT_CHANNEL !
 [ 56832 ,code -32768 ,code 56832 ,code -1 ,code  ]
   
SAT_PULSE_BWDTH @
S>D
 D*
TEMPL1 2!
SAT_FOV_SCALE @
S>D
 [ 56832 ,code 1 ,code 56832 ,code 0 ,code  ]
 D*
TEMPL2 2!
TEMPL2 q2@
   
GRAD_VARL q2@
 D*
TEMPL2 2!
TEMPL1 q2@
   
TEMPL2 q2@
 D/
TEMPL4 2!
DACMAXLONG q2@
   
TEMPL4 q2@
 D+
DROP
RET !
RET @
   
0 noop
 <
IF
." PB["
PB_INDEX @
   
1 noop
 +
 .
." ] thk too small!"
 CR
                                      XGOTO 0
THEN
TEMPL4 q2@
DROP
GS_SAT !
TEMPL4 q2@
DROP
PB_INDEX @
2* PB_GS_SAT +
!
NO_SLICES @
SLICE_INTERLEAVE @
CURRENT_SLICE @
   
1 noop
 -
ORDERTIMETOPOS
POS_INDEX !
 [ 56832 ,code 1 ,code 56832 ,code 0 ,code  ]
   
SAT_OFFSET @
S>D
 D*
   
SAT_PULSE_BWDTH @
S>D
 D*
TEMPL1 2!
0 noop
S>D
TEMPL2 2!
TEMPL2 q2@
   
TEMPL1 q2@
 D+
   
SAT_FOV_SCALE @
S>D
 D/
SAT_SLICE_FREQ_LONG 2!
SAT_SLICE_FREQ_LONG q2@
DROP
FOV_SAT_SLICE_FREQ !
0 noop
KHZ_NEW3 !
0 noop
HZ_NEW3 !
SAT_SLICE_FREQ_LONG q2@
   
 [ 56832 ,code -32767 ,code 56832 ,code -1 ,code  ]
 D<
   
SAT_SLICE_FREQ_LONG q2@
   
 [ 56832 ,code 32767 ,code 56832 ,code 0 ,code  ]
 D>
 OR
IF
SAT_SLICE_FREQ_LONG q2@
   
 [ 56832 ,code 32767 ,code 56832 ,code 0 ,code  ]
 D/REM
DROP
FOV_SAT_SLICE_FREQ !
 [ 56832 ,code 32 ,code ]
S>D
SAT_SLICE_FREQ_LONG q2@
   
 [ 56832 ,code 32767 ,code ]
S>D
 D/
 D*
DROP
KHZ_NEW3 !
 [ 56832 ,code 767 ,code ]
S>D
SAT_SLICE_FREQ_LONG q2@
   
 [ 56832 ,code 32767 ,code ]
S>D
 D/
 D*
DROP
HZ_NEW3 !
THEN
KHZ_NEW3 @
PB_INDEX @
2* PB_KHZ +
!
HZ_NEW3 @
PB_INDEX @
2* PB_HZ +
!
FOV_SAT_SLICE_FREQ @
PB_INDEX @
2* PB_FREQ +
!
[ 56832 ,code 8 ,code ] 15 far@
IF
." Pre-sat block ["
PB_INDEX @
 .
." ], gs_sat = "
GS_SAT @
 .
."   sat_freq = "
FOV_SAT_SLICE_FREQ @
 .
 CR
THEN
THEN
PB_INDEX @
   
1 noop
 +
PB_INDEX !
PB_INDEX @
   
6 noop
 =
 UNTIL
THEN
LABEL 1
[ 56832 ,code 8 ,code ] 15 far@
IF
." No of PBs = "
NO_PB @
 .
 CR
THEN
0 noop
0 noop
 [ 56832 ,code -232 ,code ]
Set_board_Multipliers
0 noop
0 noop
 [ 56832 ,code -240 ,code ]
Set_board_Multipliers
8 noop
20 noop
 [ 56832 ,code -236 ,code ]
 [ 56832 ,code -228 ,code ]
Set_addr_and_waits
 [ 56832 ,code -236 ,code ]
Append_Boards_Ready
 [ 56832 ,code -228 ,code ]
Append_Boards_Ready
MR3031_GO
0 noop
2* GRAD_VAR +
@
UNSIGNEDTOLONG
   
2 noop
S>D
 D/
DROP
0 noop
2* GRAD_VAR_L +
!
1 noop
2* GRAD_VAR +
@
UNSIGNEDTOLONG
   
2 noop
S>D
 D/
DROP
1 noop
2* GRAD_VAR_L +
!
2 noop
2* GRAD_VAR +
@
UNSIGNEDTOLONG
   
2 noop
S>D
 D/
DROP
2 noop
2* GRAD_VAR_L +
!
3 noop
2* GRAD_VAR +
@
UNSIGNEDTOLONG
   
2 noop
S>D
 D/
DROP
3 noop
2* GRAD_VAR_L +
!
[ 56832 ,code 20 ,code ] 15 far@
[ 56832 ,code 18 ,code ] 15 far@
[ 56832 ,code 16 ,code ] 15 far@
3 noop
2* GRAD_VAR_L +
@
0 noop
2* GRAD_VAR_L +
@
2 noop
2* GRAD_VAR_L +
@
0 noop
2* GRAD_VAR_L +
@
1 noop
2* GRAD_VAR_L +
@
0 noop
2* GRAD_VAR_L +
@
MR3040_CREATEBASEMATRIX
TEMP_MAC !
TEMP_MAC @
IF
." Could not create base matrix, status = "
TEMP_MAC @
 .
 CR
                                      XGOTO 0
THEN
[ 56832 ,code 99 ,code ] us
0 noop
MR3040_SETLISTADDRESS
MR3040_INITLIST
TEMP_3040 !
0 noop
 [ 56832 ,code 130 ,code ]
 [ 56832 ,code 50 ,code ]
1 noop
MR3040_OUTPUT
 [ 56832 ,code 255 ,code ]
0 noop
0 noop
0 noop
CREATEMATRIXTEST
IF
                                      XGOTO 0
THEN
[ 56832 ,code 99 ,code ] us
 [ 56832 ,code 511 ,code ]
0 noop
0 noop
0 noop
CREATEMATRIXTEST
IF
                                      XGOTO 0
THEN
[ 56832 ,code 99 ,code ] us
TEMP_3040 @
 [ 56832 ,code 546 ,code ]
MR3040_SETLIST
 [ 56832 ,code 255 ,code ]
MR3040_SELECTMATRIX
 [ 56832 ,code 546 ,code ]
MR3040_START
[ 56832 ,code 999 ,code ] us
TRAMP @
   
5 noop
 /
CLOCK !
CLOCK @
MR3040_CLOCK
TPLAT @
   
CLOCK @
   
10 noop
 /
 n/rem
S>D
TEMPL1 2!
TEMPL1 q2@
   
0 noop
S>D
 D>
IF
." The ramp time selected is invalid"
 CR
." Refer to ramp time conditions at the "
 CR
." start of this PPL file"
 CR
                                      XGOTO 0
THEN
0 noop
MR3040_SETLISTADDRESS
MR3040_INITLIST
ZERO_LIST !
0 noop
 [ 56832 ,code 130 ,code ]
 [ 56832 ,code 50 ,code ]
1 noop
MR3040_OUTPUT
MR3040_INITLIST
SLICE_LIST !
0 noop
0 noop
 [ 56832 ,code 50 ,code ]
1 noop
MR3040_OUTPUT
0 noop
MR3040_HOLD
0 noop
13 noop
 [ 56832 ,code 50 ,code ]
1 noop
MR3040_OUTPUT
MR3040_INITLIST
SLICE_LIST_RP !
0 noop
26 noop
 [ 56832 ,code 50 ,code ]
1 noop
MR3040_OUTPUT
[ 56832 ,code 146 ,code ] 15 far@
CLOCK @
 [ 56832 ,code 39 ,code ]
MR3040_DELAY
0 noop
 [ 56832 ,code 39 ,code ]
 [ 56832 ,code 50 ,code ]
1 noop
MR3040_OUTPUT
DIFF_CLOCK @
MR3040_CLOCK
MR3040_INITLIST
DIFF_LIST !
[ 56832 ,code 106 ,code ] 15 far@
IF
0 noop
 [ 56832 ,code 156 ,code ]
 [ 56832 ,code 50 ,code ]
1 noop
MR3040_OUTPUT
0 noop
MR3040_HOLD
0 noop
 [ 56832 ,code 117 ,code ]
 [ 56832 ,code 50 ,code ]
1 noop
MR3040_OUTPUT
THEN
0 noop
0 noop
 [ 56832 ,code 50 ,code ]
1 noop
MR3040_OUTPUT
0 noop
MR3040_HOLD
0 noop
13 noop
 [ 56832 ,code 50 ,code ]
1 noop
MR3040_OUTPUT
DIFF_CLOCK @
MR3040_CLOCK
MR3040_INITLIST
DIFF_LIST2 !
0 noop
0 noop
 [ 56832 ,code 50 ,code ]
1 noop
MR3040_OUTPUT
0 noop
MR3040_HOLD
0 noop
13 noop
 [ 56832 ,code 50 ,code ]
1 noop
MR3040_OUTPUT
[ 56832 ,code 106 ,code ] 15 far@
IF
0 noop
 [ 56832 ,code 156 ,code ]
 [ 56832 ,code 50 ,code ]
1 noop
MR3040_OUTPUT
0 noop
MR3040_HOLD
0 noop
 [ 56832 ,code 117 ,code ]
 [ 56832 ,code 50 ,code ]
1 noop
MR3040_OUTPUT
THEN
CLOCK @
MR3040_CLOCK
MR3040_INITLIST
READ_LIST_DP !
0 noop
0 noop
 [ 56832 ,code 50 ,code ]
1 noop
MR3040_OUTPUT
[ 56832 ,code 150 ,code ] 15 far@
CLOCK @
13 noop
MR3040_DELAY
0 noop
13 noop
 [ 56832 ,code 50 ,code ]
1 noop
MR3040_OUTPUT
MR3040_INITLIST
PHASE_LIST_DP !
0 noop
0 noop
 [ 56832 ,code 50 ,code ]
1 noop
MR3040_OUTPUT
[ 56832 ,code 148 ,code ] 15 far@
   
0 noop
 >
IF
[ 56832 ,code 148 ,code ] 15 far@
CLOCK @
13 noop
MR3040_DELAY
THEN
0 noop
13 noop
 [ 56832 ,code 50 ,code ]
1 noop
MR3040_OUTPUT
MR3040_INITLIST
READ_LIST_EPI !
ISSINGLEECHO @
IF
0 noop
0 noop
 [ 56832 ,code 50 ,code ]
1 noop
MR3040_OUTPUT
TPLAT @
CLOCK @
13 noop
MR3040_DELAY
0 noop
13 noop
 [ 56832 ,code 50 ,code ]
1 noop
MR3040_OUTPUT
 ELSE
NO_SWITCHES_2 @
   
NO_SEGMENTS @
 /
   
1 noop
 -
MR3040_LOOPCOUNT
4 noop
0 noop
 [ 56832 ,code 50 ,code ]
1 noop
MR3040_OUTPUT
TPLAT @
CLOCK @
13 noop
MR3040_DELAY
0 noop
13 noop
 [ 56832 ,code 50 ,code ]
1 noop
MR3040_OUTPUT
0 noop
26 noop
 [ 56832 ,code 50 ,code ]
1 noop
MR3040_OUTPUT
TPLAT @
CLOCK @
 [ 56832 ,code 39 ,code ]
MR3040_DELAY
8 noop
 [ 56832 ,code 39 ,code ]
 [ 56832 ,code 50 ,code ]
1 noop
MR3040_OUTPUT
THEN
MR3040_INITLIST
PHASE_LIST_EPI_SHORT !
TRAMP @
CLOCK @
13 noop
MR3040_DELAY
NO_SWITCHES @
   
NO_SEGMENTS @
 /
   
1 noop
 -
MR3040_LOOPCOUNT
4 noop
0 noop
 [ 56832 ,code 50 ,code ]
1 noop
MR3040_OUTPUT
TPLAT @
   
TRAMP @
 +
   
[ 56832 ,code 86 ,code ] 15 far@
 +
CLOCK @
13 noop
MR3040_DELAY
0 noop
 [ 56832 ,code 156 ,code ]
 [ 56832 ,code 50 ,code ]
1 noop
MR3040_OUTPUT
8 noop
 [ 56832 ,code 117 ,code ]
 [ 56832 ,code 50 ,code ]
1 noop
MR3040_OUTPUT
TPLAT @
   
10 noop
 [ 45207 ,code 48662 ,code ] swapdrop
   
CLOCK @
 /
TPLAT_CLOCK !
MR3040_INITLIST
PHASE_LIST_EPI !
ISSINGLEECHO @
 h0=
IF
BLIP_ON @
   
0 noop
 =
IF
0 noop
0 noop
 [ 56832 ,code 50 ,code ]
1 noop
MR3040_OUTPUT
0 noop
MR3040_HOLD
0 noop
13 noop
 [ 56832 ,code 50 ,code ]
1 noop
MR3040_OUTPUT
THEN
BLIP_ON @
   
1 noop
 =
IF
TRAMP @
CLOCK @
0 noop
MR3040_DELAY
ACQTRAIN @
   
0 noop
 =
IF
NO_SWITCHES_TOTAL @
   
NO_SEGMENTS @
 /
   
2 noop
 -
MR3040_LOOPCOUNT
THEN
4 noop
0 noop
1 noop
TPLAT_CLOCK @
MR3040_OUTPUT
0 noop
0 noop
 [ 56832 ,code 50 ,code ]
1 noop
MR3040_OUTPUT
8 noop
13 noop
 [ 56832 ,code 50 ,code ]
1 noop
MR3040_OUTPUT
THEN
THEN
MR3040_INITLIST
CHESS_LIST !
0 noop
0 noop
 [ 56832 ,code 50 ,code ]
1 noop
MR3040_OUTPUT
[ 56832 ,code 74 ,code ] 15 far@
CLOCK @
13 noop
MR3040_DELAY
0 noop
13 noop
 [ 56832 ,code 50 ,code ]
1 noop
MR3040_OUTPUT
MR3040_INITLIST
CHESS_LIST_NEG !
0 noop
26 noop
 [ 56832 ,code 50 ,code ]
1 noop
MR3040_OUTPUT
[ 56832 ,code 74 ,code ] 15 far@
CLOCK @
 [ 56832 ,code 39 ,code ]
MR3040_DELAY
0 noop
 [ 56832 ,code 39 ,code ]
 [ 56832 ,code 50 ,code ]
1 noop
MR3040_OUTPUT
MR3040_INITLIST
SAT_LIST !
0 noop
0 noop
 [ 56832 ,code 50 ,code ]
1 noop
MR3040_OUTPUT
0 noop
MR3040_HOLD
0 noop
 [ 56832 ,code 52 ,code ]
 [ 56832 ,code 50 ,code ]
1 noop
MR3040_OUTPUT
0 noop
MR3040_HOLD
0 noop
 [ 56832 ,code 65 ,code ]
 [ 56832 ,code 50 ,code ]
1 noop
MR3040_OUTPUT
MR3040_INITLIST
MTC_LIST !
0 noop
0 noop
 [ 56832 ,code 50 ,code ]
1 noop
MR3040_OUTPUT
0 noop
MR3040_HOLD
0 noop
13 noop
 [ 56832 ,code 50 ,code ]
1 noop
MR3040_OUTPUT
[ 56832 ,code 34 ,code ] 15 far@
IF
19 noop
dup6g! 24 g!
THEN
0 noop
SETSYNC
SYNC
STARTTIMER
0 noop
IMAGE_AV !
LABEL 2
[ 56832 ,code 52 ,code ] 15 far@
GP_ON_STORE !
0 noop
DISAQU_CNT !
[ 56832 ,code 104 ,code ] 15 far@
[ 56832 ,code 160 ,code ] 15 far!
0 noop
EXPT !
0 noop
[ 56832 ,code 162 ,code ] 15 far!
LABEL 3
0 noop
B_STEP_CNT !
LABEL 4
BIG_DELTA @
INTTOLONG
   
BIG_DELTA_MULT @
INTTOLONG
 D*
BIG_DELTAL 2!
TRAMP @
S>F
 [ 56832 ,code 0 ,code 56832 ,code 31250 ,code 56832 ,code 20 ,code ]
 F/
FTRAMP F!
SM_DELTA @
S>F
 [ 56832 ,code 0 ,code 56832 ,code 31250 ,code 56832 ,code 20 ,code ]
 F/
FSM_DELTA F!
BIG_DELTAL q2@
D>F
 [ 56832 ,code 0 ,code 56832 ,code 31250 ,code 56832 ,code 20 ,code ]
 F/
FBIG_DELTA F!
FSM_DELTA F@
   
FSM_DELTA F@
 F*
   
FBIG_DELTA F@
   
FSM_DELTA F@
   
3 noop
S>F
 F/
 F-
 F*
FTEMP1 F!
FTEMP1 F@
   
FTRAMP F@
   
FTRAMP F@
 F*
   
FTRAMP F@
 F*
   
30 noop
S>F
 F/
 F+
FTEMP1 F!
FTEMP1 F@
   
FSM_DELTA F@
   
FTRAMP F@
 F*
   
FTRAMP F@
 F*
   
6 noop
S>F
 F/
 F-
FTEMP1 F!
B_STEP_CNT @
2* B_STEPS_ARRAY +
@
S>F
FTEMP1 F@
 F/
FSQRT
FTEMP1 F!
FTEMP1 F@
   
 [ 56832 ,code 60939 ,code 56832 ,code 25735 ,code 56832 ,code 3 ,code ]
 F/
   
0 noop
2* GRAD_VAR +
@
S>F
 F/
   
 [ 56832 ,code -32768 ,code 56832 ,code 0 ,code  ]
D>F
 F*
SINT
DIFF_GRAD !
[ 56832 ,code 104 ,code ] 15 far@
   
0 noop
 >
   
DIFF_GRAD @
   
 [ 56832 ,code 30000 ,code ]
 >
 &&
IF
." Diffusion gradient amp "
DIFF_GRAD @
 .
." DAC is too high"
 CR
                                      XGOTO 0
THEN
B_STEP_CNT @
DIFF_DIR_CNT !
LABEL 5
EXPT @
   
[ 56832 ,code 162 ,code ] 15 far@
2* NAV_IND +
@
 =
   
NAV_ON @
   
1 noop
 =
 &&
   
[ 56832 ,code 162 ,code ] 15 far@
   
NO_NAVS @
 <
 &&
   
VALIDATE @
   
0 noop
 =
 &&
IF
1 noop
[ 56832 ,code 158 ,code ] 15 far!
0 noop
[ 56832 ,code 52 ,code ] 15 far!
0 noop
[ 56832 ,code 104 ,code ] 15 far!
[ 56832 ,code 162 ,code ] 15 far@
   
1 noop
 +
[ 56832 ,code 162 ,code ] 15 far!
 ELSE
0 noop
[ 56832 ,code 158 ,code ] 15 far!
GP_ON_STORE @
[ 56832 ,code 52 ,code ] 15 far!
[ 56832 ,code 160 ,code ] 15 far@
[ 56832 ,code 104 ,code ] 15 far!
THEN
[ 56832 ,code 112 ,code ] 15 far@
   
[ 56832 ,code 12 ,code ] 15 far@
 >
IF
." tcrush (diff) ("
[ 56832 ,code 112 ,code ] 15 far@
 .
." us) can not be longer than tcrush ("
[ 56832 ,code 12 ,code ] 15 far@
 .
." us)"
                                      XGOTO 0
THEN
[ 56832 ,code 12 ,code ] 15 far@
[ 56832 ,code 114 ,code ] 15 far!
[ 56832 ,code 104 ,code ] 15 far@
   
DIFF_GRAD @
DIFF_DIR_CNT @
   
3 noop
 [ 45207 ,code 48662 ,code ] swapdrop
2* DIFF_GRAD_DIR +
@
 [ 56832 ,code 1000 ,code ]
 */
 [ 45207 ,code 48662 ,code ] swapdrop
DIFF_READ !
[ 56832 ,code 104 ,code ] 15 far@
   
DIFF_GRAD @
DIFF_DIR_CNT @
   
3 noop
 [ 45207 ,code 48662 ,code ] swapdrop
   
1 noop
 +
2* DIFF_GRAD_DIR +
@
 [ 56832 ,code 1000 ,code ]
 */
 [ 45207 ,code 48662 ,code ] swapdrop
DIFF_PHASE !
[ 56832 ,code 104 ,code ] 15 far@
   
DIFF_GRAD @
DIFF_DIR_CNT @
   
3 noop
 [ 45207 ,code 48662 ,code ] swapdrop
   
2 noop
 +
2* DIFF_GRAD_DIR +
@
 [ 56832 ,code 1000 ,code ]
 */
 [ 45207 ,code 48662 ,code ] swapdrop
DIFF_SLICE !
DIFF_READ @
   
0 noop
 !=
   
DIFF_PHASE @
   
0 noop
 !=
 ||
   
DIFF_SLICE @
   
0 noop
 !=
 ||
IF
[ 56832 ,code 112 ,code ] 15 far@
[ 56832 ,code 114 ,code ] 15 far!
THEN
DIFF_READ @
DIFF_READ1 !
DIFF_PHASE @
DIFF_PHASE1 !
DIFF_SLICE @
DIFF_SLICE1 !
HOSTREQUEST
drop
0 noop
[ 56832 ,code 166 ,code ] 15 far!
1 noop
[ 56832 ,code 168 ,code ] 15 far!
LABEL 6
[ 56832 ,code 170 ,code ] 15 far@
   
0 noop
 >
IF
[ 56832 ,code 166 ,code ] 15 far@
   
0 noop
 =
IF
[ 56832 ,code 168 ,code ] 15 far@
[ 56832 ,code 50 ,code ] 15 far!
 ELSE
 [ 56832 ,code -1 ,code ]
   
[ 56832 ,code 168 ,code ] 15 far@
 [ 45207 ,code 48662 ,code ] swapdrop
[ 56832 ,code 50 ,code ] 15 far!
THEN
THEN
0 noop
CURRENT_SLICE !
0 noop
SLICE_BATCH_START !
LABEL 7
[ 56832 ,code 34 ,code ] 15 far@
   
[ 56832 ,code 72 ,code ] 15 far@
   
0 noop
 =
 &&
IF
 [ 56832 ,code 1500 ,code ]
WAITTIMER
BEGIN
NOOP
[ 56832 ,code 1 ,code ] 24G@SWAPAND
   
0 noop
 !=
 UNTIL
STARTTIMER
THEN
0 noop
CURRENT_VIEW !
LABEL 8
 [ 56832 ,code 100 ,code ]
   
ASYMM @
 -
S>D
TEMPL1 2!
GP_INIT_VAR_RESCALE @
S>D
TEMPL2 2!
TEMPL1 q2@
   
TEMPL2 q2@
 D*
   
 [ 56832 ,code 100 ,code 56832 ,code 0 ,code  ]
 D/
DROP
GP_VAR !
[ 56832 ,code 34 ,code ] 15 far@
IF
 [ 56832 ,code 1500 ,code ]
WAITTIMER
BEGIN
NOOP
[ 56832 ,code 1 ,code ] 24G@SWAPAND
   
0 noop
 !=
 UNTIL
STARTTIMER
THEN
0 noop
VIEW_AV !
LABEL 9
SLICE_BATCH_START @
CURRENT_SLICE !
LABEL 10
CURRENT_SLICE @
   
1 noop
 +
CURRENT_SLICE !
0 noop
SLICE_AV !
0 noop
NO_ACQ !
[ 56832 ,code 22 ,code ] 15 far@
[ 56832 ,code 62 ,code ] 15 far@
 [ 56832 ,code 90 ,code ]
 */
[ 56832 ,code 56 ,code ] 15 far!
[ 56832 ,code 22 ,code ] 15 far@
[ 56832 ,code 60 ,code ] 15 far@
 [ 56832 ,code 100 ,code ]
 */
[ 56832 ,code 58 ,code ] 15 far!
[ 56832 ,code 56 ,code ] 15 far@
   
 [ 56832 ,code 2047 ,code ]
 >
IF
 [ 56832 ,code 2047 ,code ]
[ 56832 ,code 56 ,code ] 15 far!
THEN
[ 56832 ,code 58 ,code ] 15 far@
   
 [ 56832 ,code 2047 ,code ]
 >
IF
 [ 56832 ,code 2047 ,code ]
[ 56832 ,code 58 ,code ] 15 far!
THEN
BATCH_INTERLEAVE @
NO_SLICES @
SLICE_INTERLEAVE @
BATCH_SLICES @
CURRENT_SLICE @
   
1 noop
 -
BATCHTIMETOPOS
POS_INDEX !
POS_INDEX @
2* FOV_SLICE_OFF +
@
S>D
 [ 56832 ,code 1 ,code 56832 ,code 0 ,code  ]
 D*
   
PULSE_BWDTH @
S>D
 D*
   
SCALE_SLICE_OFF @
S>D
 [ 56832 ,code 1 ,code 56832 ,code 0 ,code  ]
 D*
 D/
SLICE_FREQ_LONG 2!
SLICE_FREQ_LONG q2@
DROP
FOV_SLICE_FREQ !
0 noop
KHZ_NEW !
0 noop
HZ_NEW !
SLICE_FREQ_LONG q2@
   
 [ 56832 ,code -32767 ,code 56832 ,code -1 ,code  ]
 D<
   
SLICE_FREQ_LONG q2@
   
 [ 56832 ,code 32767 ,code 56832 ,code 0 ,code  ]
 D>
 OR
IF
SLICE_FREQ_LONG q2@
   
 [ 56832 ,code 32767 ,code 56832 ,code 0 ,code  ]
 D/REM
DROP
FOV_SLICE_FREQ !
 [ 56832 ,code 32 ,code ]
S>D
SLICE_FREQ_LONG q2@
   
 [ 56832 ,code 32767 ,code ]
S>D
 D/
 D*
DROP
KHZ_NEW !
 [ 56832 ,code 767 ,code ]
S>D
SLICE_FREQ_LONG q2@
   
 [ 56832 ,code 32767 ,code ]
S>D
 D/
 D*
DROP
HZ_NEW !
THEN
SCALE_READ_OFF @
S>D
 [ 56832 ,code 1000 ,code 56832 ,code 0 ,code  ]
 D/
TEMPL1 2!
TEMPL1 q2@
   
SAMPLE_PERIOD @
S>D
 D*
TEMPL1 2!
POS_INDEX @
2* FOV_READ_OFF +
@
S>D
 [ 56832 ,code 10000 ,code 56832 ,code 0 ,code  ]
 D*
READ_FREQ_LONG 2!
READ_FREQ_LONG q2@
   
TEMPL1 q2@
 D/
READ_FREQ_LONG 2!
READ_FREQ_LONG q2@
DROP
FOV_READ_FREQ !
0 noop
KHZ_NEW2 !
0 noop
HZ_NEW2 !
READ_FREQ_LONG q2@
   
 [ 56832 ,code -32767 ,code 56832 ,code -1 ,code  ]
 D<
   
READ_FREQ_LONG q2@
   
 [ 56832 ,code 32767 ,code 56832 ,code 0 ,code  ]
 D>
 OR
IF
READ_FREQ_LONG q2@
   
 [ 56832 ,code 32767 ,code 56832 ,code 0 ,code  ]
 D/REM
DROP
FOV_READ_FREQ !
 [ 56832 ,code 32 ,code ]
S>D
READ_FREQ_LONG q2@
   
 [ 56832 ,code 32767 ,code ]
S>D
 D/
 D*
DROP
KHZ_NEW2 !
 [ 56832 ,code 767 ,code ]
S>D
READ_FREQ_LONG q2@
   
 [ 56832 ,code 32767 ,code ]
S>D
 D/
 D*
DROP
HZ_NEW2 !
THEN
SCALE_PHASE_OFF @
PHASE_RES @
 [ 56832 ,code 1000 ,code ]
 */
TEMP_MAC !
POS_INDEX @
2* FOV_PHASE_OFF +
@
 [ 56832 ,code 360 ,code ]
TEMP_MAC @
 */
FOV_PHASE_DEG !
FOV_PHASE_DEG @
   
0 noop
 <
IF
FOV_PHASE_DEG @
   
 [ 56832 ,code 360 ,code ]
 [ 56832 ,code 1000 ,code ]
PHASE_RES @
 */
 +
FOV_PHASE_DEG !
THEN
 [ 56832 ,code 1600 ,code 56832 ,code 0 ,code  ]
   
READ_FREQ_LONG q2@
 D*
 QDNEGATE
   
 [ 56832 ,code 875 ,code 56832 ,code 0 ,code  ]
   
NO_SEGMENTS @
INTTOLONG
 D*
 D/
DROP
[ 56832 ,code 110 ,code ] 15 far!
READ_FREQ_LONG q2@
 QDNEGATE
   
NO_SWITCHES @
INTTOLONG
 D/
DROP
FOV_BLIP_FREQ !
[ 56832 ,code 184 ,code ] 15 far@
SYSTEMOUT
0 noop
FREQUENCY_BUFFER
[ 56832 ,code 24 ,code ] 15 far@
[ 56832 ,code 26 ,code ] 15 far@
   
KHZ_NEW @
 +
[ 56832 ,code 28 ,code ] 15 far@
   
HZ_NEW @
 +
[ 56832 ,code 30 ,code ] 15 far@
FREQUENCY
FOV_SLICE_FREQ @
 0-
   
SLAB_OFFSET_FREQ @
 +
OFFSET_FREQUENCY
RESET_FREQUENCY
FOV_READ_FREQ @
   
[ 56832 ,code 32 ,code ] 15 far@
 +
S>D
TEMPL3 2!
TEMPL3 q2@
   
DACMAXLONG q2@
 D+
   
0 noop
S>D
 D<
   
TEMPL3 q2@
   
DACMAXLONG q2@
 D-
   
0 noop
S>D
 D>
 OR
IF
." Reduce receive frequency"
 CR
                                      XGOTO 0
THEN
1 noop
FREQUENCY_BUFFER
[ 56832 ,code 24 ,code ] 15 far@
[ 56832 ,code 26 ,code ] 15 far@
   
KHZ_NEW2 @
 +
[ 56832 ,code 28 ,code ] 15 far@
   
HZ_NEW2 @
 +
[ 56832 ,code 30 ,code ] 15 far@
FREQUENCY
FOV_READ_FREQ @
   
[ 56832 ,code 32 ,code ] 15 far@
 +
   
FOV_BLIP_FREQ @
 +
OFFSET_FREQUENCY
3 noop
FREQUENCY_BUFFER
[ 56832 ,code 24 ,code ] 15 far@
[ 56832 ,code 26 ,code ] 15 far@
   
KHZ_NEW @
 +
[ 56832 ,code 28 ,code ] 15 far@
   
HZ_NEW @
 +
[ 56832 ,code 30 ,code ] 15 far@
FREQUENCY
FOV_SLICE_FREQ @
OFFSET_FREQUENCY
[ 56832 ,code 82 ,code ] 15 far@
IF
4 noop
FREQUENCY_BUFFER
[ 56832 ,code 24 ,code ] 15 far@
[ 56832 ,code 26 ,code ] 15 far@
[ 56832 ,code 28 ,code ] 15 far@
[ 56832 ,code 30 ,code ] 15 far@
FREQUENCY
[ 56832 ,code 80 ,code ] 15 far@
OFFSET_FREQUENCY
THEN
[ 56832 ,code 188 ,code ] 15 far@
IF
5 noop
FREQUENCY_BUFFER
[ 56832 ,code 24 ,code ] 15 far@
[ 56832 ,code 26 ,code ] 15 far@
[ 56832 ,code 28 ,code ] 15 far@
[ 56832 ,code 30 ,code ] 15 far@
FREQUENCY
NO_EXPERIMENTS @
   
1 noop
 >
IF
EXPT @
   
NAV_ON @
 -
RET !
[ 56832 ,code 170 ,code ] 15 far@
IF
RET @
   
1 noop
 -
   
2 noop
 /
RET !
THEN
RET @
   
0 noop
 <
IF
0 noop
RET !
THEN
MTC_ARRAY_ON @
   
0 noop
 =
IF
MTC_FREQ_MAX @
   
MTC_FREQ_STEP @
   
RET @
 [ 45207 ,code 48662 ,code ] swapdrop
 +
[ 56832 ,code 204 ,code ] 15 far!
 ELSE
RET @
2* MTC_FREQ_ARRAY +
@
[ 56832 ,code 204 ,code ] 15 far!
THEN
THEN
[ 56832 ,code 204 ,code ] 15 far@
OFFSET_FREQUENCY
THEN
LABEL 11
TACQ q2@
   
 [ 56832 ,code 100 ,code ]
   
ASYMM @
 -
S>D
 D*
   
 [ 56832 ,code 200 ,code 56832 ,code 0 ,code  ]
 D/
TEMPL2 2!
TSEL90 @
   
2 noop
 /
   
TRAMP @
   
4 noop
 [ 45207 ,code 48662 ,code ] swapdrop
 +
   
[ 56832 ,code 146 ,code ] 15 far@
 +
   
TSEL180 @
   
2 noop
 /
 +
   
[ 56832 ,code 114 ,code ] 15 far@
 +
   
20 noop
 +
INTTOLONG
MIN_PRE 2!
MIN_PRE q2@
   
[ 56832 ,code 104 ,code ] 15 far@
S>D
SM_DELTA @
   
DIFF_TRAMP @
 +
INTTOLONG
 D*
 D+
MIN_PRE 2!
MIN_PRE q2@
   
[ 56832 ,code 104 ,code ] 15 far@
   
[ 56832 ,code 106 ,code ] 15 far@
 [ 45207 ,code 48662 ,code ] swapdrop
S>D
SM_DELTA1 @
   
DIFF_TRAMP @
 +
INTTOLONG
 D*
 D+
MIN_PRE 2!
TSEL180 @
   
2 noop
 /
   
3 noop
   
TRAMP @
 [ 45207 ,code 48662 ,code ] swapdrop
 +
   
[ 56832 ,code 150 ,code ] 15 far@
 +
   
[ 56832 ,code 114 ,code ] 15 far@
 +
INTTOLONG
   
TEMPL2 q2@
 D+
   
 [ 56832 ,code 30 ,code 56832 ,code 0 ,code  ]
 D+
   
[ 56832 ,code 70 ,code ] 15 far@
   
10 noop
 /
INTTOLONG
 D+
   
 [ 56832 ,code 35 ,code 56832 ,code 0 ,code  ]
 D+
MIN_POST 2!
MIN_POST q2@
   
[ 56832 ,code 104 ,code ] 15 far@
S>D
SM_DELTA @
   
DIFF_TRAMP @
 +
INTTOLONG
 D*
 D+
MIN_POST 2!
MIN_POST q2@
   
[ 56832 ,code 104 ,code ] 15 far@
   
[ 56832 ,code 106 ,code ] 15 far@
 [ 45207 ,code 48662 ,code ] swapdrop
S>D
SM_DELTA1 @
   
DIFF_TRAMP @
 +
INTTOLONG
 D*
 D+
MIN_POST 2!
[ 56832 ,code 92 ,code ] 15 far@
   
0 noop
 =
IF
[ 56832 ,code 4 ,code ] 15 far@
   
0 noop
 =
IF
MIN_POST q2@
   
MIN_PRE q2@
 D>
IF
MIN_POST q2@
TRUE_HALF_TE_US 2!
THEN
MIN_PRE q2@
   
MIN_POST q2@
 D>
IF
MIN_PRE q2@
TRUE_HALF_TE_US 2!
THEN
TRUE_HALF_TE_US q2@
   
 [ 56832 ,code 2 ,code 56832 ,code 0 ,code  ]
 D*
TE_US_LONG 2!
TE_US_LONG q2@
MIN_TE 2!
TRUE_HALF_TE_US q2@
   
MIN_PRE q2@
 D-
TEMPL1 2!
TRUE_HALF_TE_US q2@
   
MIN_POST q2@
 D-
TEMPL2 2!
 ELSE
[ 56832 ,code 4 ,code ] 15 far@
INTTOLONG
   
 [ 56832 ,code 500 ,code 56832 ,code 0 ,code  ]
 D*
TRUE_HALF_TE_US 2!
 [ 56832 ,code 2 ,code 56832 ,code 0 ,code  ]
   
TRUE_HALF_TE_US q2@
 D*
TE_US_LONG 2!
TRUE_HALF_TE_US q2@
   
MIN_PRE q2@
 D-
TEMPL1 2!
TRUE_HALF_TE_US q2@
   
MIN_POST q2@
 D-
TEMPL2 2!
MIN_POST q2@
   
MIN_PRE q2@
 D< NOT
IF
MIN_POST q2@
   
 [ 56832 ,code 2 ,code 56832 ,code 0 ,code  ]
 D*
MIN_TE 2!
THEN
MIN_POST q2@
   
MIN_PRE q2@
 D<
IF
MIN_PRE q2@
   
 [ 56832 ,code 2 ,code 56832 ,code 0 ,code  ]
 D*
MIN_TE 2!
THEN
TEMPL2 q2@
   
0 noop
S>D
 D> NOT
   
TEMPL1 q2@
   
0 noop
S>D
 D> NOT
 ||
IF
." TE is too short, increase to "
MIN_TE q2@
   
 [ 56832 ,code 1000 ,code 56832 ,code 0 ,code  ]
 D/
   
1 noop
S>D
 D+
DROP
 .
."  ms (="
MIN_TE q2@
 D.
."  us)"
 CR
                                      XGOTO 0
THEN
THEN
 ELSE
0 noop
[ 56832 ,code 104 ,code ] 15 far!
TACQ q2@
   
 [ 56832 ,code 100 ,code ]
   
ASYMM @
 -
S>D
 D*
   
 [ 56832 ,code 200 ,code 56832 ,code 0 ,code  ]
 D/
TEMPL2 2!
TSEL90 @
   
2 noop
 /
   
TRAMP @
   
3 noop
 [ 45207 ,code 48662 ,code ] swapdrop
 +
   
TREF @
 +
INTTOLONG
   
TEMPL2 q2@
 D+
   
 [ 56832 ,code 35 ,code ]
S>D
 D+
MIN_TE 2!
[ 56832 ,code 4 ,code ] 15 far@
   
0 noop
 =
IF
0 noop
S>D
TE_DELAY_GRADIENT_ECHO 2!
MIN_TE q2@
TE_US_LONG 2!
 ELSE
[ 56832 ,code 4 ,code ] 15 far@
INTTOLONG
   
 [ 56832 ,code 1000 ,code 56832 ,code 0 ,code  ]
 D*
   
[ 56832 ,code 144 ,code ] 15 far@
S>D
 D+
   
MIN_TE q2@
 D-
   
 [ 56832 ,code 10 ,code 56832 ,code 0 ,code  ]
 D*
TE_DELAY_GRADIENT_ECHO 2!
TE_DELAY_GRADIENT_ECHO q2@
   
0 noop
S>D
 D<
IF
." TE (GE) is too short, increase to "
MIN_TE q2@
   
 [ 56832 ,code 1000 ,code 56832 ,code 0 ,code  ]
 D/
   
 [ 56832 ,code 1 ,code 56832 ,code 0 ,code  ]
 D+
DROP
 .
."  ms (="
MIN_TE q2@
 D.
."  us)!"
 CR
." Try increasing asymmetry?"
 CR
                                      XGOTO 0
THEN
 [ 56832 ,code 1000 ,code 56832 ,code 0 ,code  ]
   
[ 56832 ,code 4 ,code ] 15 far@
INTTOLONG
 D*
TE_US_LONG 2!
THEN
THEN
[ 56832 ,code 104 ,code ] 15 far@
   
0 noop
 >
IF
SM_DELTA @
S>D
DIFF_TRAMP @
   
TSEL180 @
 +
   
2 noop
   
TRAMP @
   
[ 56832 ,code 114 ,code ] 15 far@
 +
 [ 45207 ,code 48662 ,code ] swapdrop
 +
INTTOLONG
 D+
BIG_DELTA_MIN 2!
BIG_DELTA_MIN q2@
   
TEMPL1 q2@
 D+
   
TEMPL2 q2@
 D+
BIG_DELTA_MAX_4_GIVEN_TE 2!
BIG_DELTAL q2@
   
BIG_DELTA_MAX_4_GIVEN_TE q2@
 D>
IF
." Big delta ("
BIG_DELTAL q2@
 D.
." ) is too big for given TE, max Big delta = "
BIG_DELTA_MAX_4_GIVEN_TE q2@
   
 [ 56832 ,code 1000 ,code 56832 ,code 0 ,code  ]
 D/
DROP
 .
."  ms ("
BIG_DELTA_MAX_4_GIVEN_TE q2@
 D.
."  us)"
 CR
                                      XGOTO 0
THEN
BIG_DELTAL q2@
   
BIG_DELTA_MIN q2@
 D<
IF
." Big delta is too small, min Big delta = "
BIG_DELTA_MIN q2@
   
 [ 56832 ,code 1000 ,code 56832 ,code 0 ,code  ]
 D/
   
1 noop
S>D
 D+
DROP
 .
."  ms ("
BIG_DELTA_MIN q2@
 D.
."  us) - currently "
BIG_DELTAL q2@
 D.
 CR
                                      XGOTO 0
THEN
THEN
[ 56832 ,code 104 ,code ] 15 far@
S>D
BIG_DELTAL q2@
   
SM_DELTA @
S>D
 D-
   
DIFF_TRAMP @
   
TSEL180 @
 +
   
2 noop
   
TRAMP @
 [ 45207 ,code 48662 ,code ] swapdrop
 +
   
2 noop
   
[ 56832 ,code 114 ,code ] 15 far@
 [ 45207 ,code 48662 ,code ] swapdrop
 +
INTTOLONG
 D-
 D*
EXTRA_DELTA 2!
TEMPL1 q2@
SPACE_PRE 2!
TEMPL2 q2@
SPACE_POST 2!
EXTRA_DELTA q2@
   
 [ 56832 ,code 2 ,code 56832 ,code 0 ,code  ]
   
SPACE_PRE q2@
 D*
 D> NOT
   
EXTRA_DELTA q2@
   
 [ 56832 ,code 2 ,code 56832 ,code 0 ,code  ]
   
SPACE_POST q2@
 D*
 D> NOT
 &&
IF
SPACE_PRE q2@
   
EXTRA_DELTA q2@
   
 [ 56832 ,code 2 ,code 56832 ,code 0 ,code  ]
 D/
 D-
EXTRA_TE_US 2!
SPACE_POST q2@
   
EXTRA_DELTA q2@
   
 [ 56832 ,code 2 ,code 56832 ,code 0 ,code  ]
 D/
 D-
EXTRA_TE2_US 2!
EXTRA_DELTA q2@
   
 [ 56832 ,code 2 ,code 56832 ,code 0 ,code  ]
 D/
EXTRA_DELTA_US 2!
EXTRA_DELTA q2@
   
 [ 56832 ,code 2 ,code 56832 ,code 0 ,code  ]
 D/
EXTRA_DELTA2_US 2!
 ELSE
EXTRA_DELTA q2@
   
SPACE_PRE q2@
 D> NOT
IF
SPACE_PRE q2@
   
EXTRA_DELTA q2@
DROP
INTTOLONG
   
 [ 56832 ,code 10 ,code 56832 ,code 0 ,code  ]
 D-
 D-
EXTRA_TE_US 2!
 [ 56832 ,code 10 ,code 56832 ,code 0 ,code  ]
EXTRA_TE2_US 2!
EXTRA_DELTA q2@
   
 [ 56832 ,code 10 ,code 56832 ,code 0 ,code  ]
 D-
EXTRA_DELTA_US 2!
 [ 56832 ,code 10 ,code 56832 ,code 0 ,code  ]
EXTRA_DELTA2_US 2!
 ELSE
EXTRA_DELTA q2@
   
SPACE_POST q2@
 D> NOT
IF
 [ 56832 ,code 10 ,code 56832 ,code 0 ,code  ]
EXTRA_TE_US 2!
SPACE_POST q2@
   
EXTRA_DELTA q2@
   
 [ 56832 ,code 2 ,code 56832 ,code 0 ,code  ]
 D/
   
 [ 56832 ,code 10 ,code 56832 ,code 0 ,code  ]
 D-
 D-
EXTRA_TE2_US 2!
 [ 56832 ,code 10 ,code 56832 ,code 0 ,code  ]
EXTRA_DELTA_US 2!
EXTRA_DELTA q2@
   
 [ 56832 ,code 10 ,code 56832 ,code 0 ,code  ]
 D-
EXTRA_DELTA2_US 2!
THEN
THEN
THEN
[ 56832 ,code 104 ,code ] 15 far@
   
0 noop
 >
IF
EXTRA_DELTA_US q2@
   
3 noop
S>D
 D<
IF
." Increase TE and Big delta by "
3 noop
S>D
EXTRA_DELTA_US q2@
 D-
   
2 noop
S>D
 D*
 D.
."  us"
 CR
                                      XGOTO 0
THEN
EXTRA_DELTA2_US q2@
   
3 noop
S>D
 D<
IF
." Increase TE by "
3 noop
S>D
EXTRA_DELTA2_US q2@
 D-
 D.
."  us"
 CR
                                      XGOTO 0
THEN
THEN
 [ 56832 ,code 10 ,code 56832 ,code 0 ,code  ]
   
EXTRA_TE_US q2@
 D*
EXTRA_TE_US 2!
 [ 56832 ,code 10 ,code 56832 ,code 0 ,code  ]
   
EXTRA_TE2_US q2@
   
 [ 56832 ,code 35 ,code ]
S>D
 D-
 D*
EXTRA_TE2_US 2!
 [ 56832 ,code 10 ,code 56832 ,code 0 ,code  ]
   
EXTRA_DELTA_US q2@
 D*
EXTRA_DELTA_US 2!
 [ 56832 ,code 10 ,code 56832 ,code 0 ,code  ]
   
EXTRA_DELTA2_US q2@
 D*
EXTRA_DELTA2_US 2!
 [ 56832 ,code -27736 ,code ]
WAITTIMER
STARTTIMER
BIG_DELTAL q2@
   
SM_DELTA @
S>D
 [ 56832 ,code 3 ,code 56832 ,code 0 ,code  ]
 D/
 D-
   
 [ 56832 ,code 500 ,code 56832 ,code 0 ,code  ]
 D+
   
 [ 56832 ,code 1000 ,code 56832 ,code 0 ,code  ]
 D/
   
 [ 56832 ,code 63 ,code 56832 ,code 0 ,code  ]
 D*
   
 [ 56832 ,code 5 ,code 56832 ,code 0 ,code  ]
 D+
   
 [ 56832 ,code 10 ,code 56832 ,code 0 ,code  ]
 D/
TEMPL1 2!
SM_DELTA @
S>D
 [ 56832 ,code 1000 ,code 56832 ,code 0 ,code  ]
 D/
TEMPL2 2!
TEMPL2 q2@
   
TEMPL2 q2@
 D*
TEMPL2 2!
 [ 56832 ,code 1 ,code 56832 ,code 0 ,code  ]
   
DIFF_READ @
S>D
 D*
   
0 noop
2* GRAD_VAR +
@
S>D
 D*
   
 [ 56832 ,code 32767 ,code 56832 ,code 0 ,code  ]
 D/
   
 [ 56832 ,code 1 ,code 56832 ,code 0 ,code  ]
   
DIFF_READ @
S>D
 D*
   
0 noop
2* GRAD_VAR +
@
S>D
 D*
   
 [ 56832 ,code 32767 ,code 56832 ,code 0 ,code  ]
 D/
 D*
TEMPL3 2!
TEMPL3 q2@
   
 [ 56832 ,code 1 ,code 56832 ,code 0 ,code  ]
   
DIFF_PHASE @
S>D
 D*
   
0 noop
2* GRAD_VAR +
@
S>D
 D*
   
 [ 56832 ,code 32767 ,code 56832 ,code 0 ,code  ]
 D/
   
 [ 56832 ,code 1 ,code 56832 ,code 0 ,code  ]
   
DIFF_PHASE @
S>D
 D*
   
0 noop
2* GRAD_VAR +
@
S>D
 D*
   
 [ 56832 ,code 32767 ,code 56832 ,code 0 ,code  ]
 D/
 D*
 D+
TEMPL3 2!
TEMPL3 q2@
   
 [ 56832 ,code 1 ,code 56832 ,code 0 ,code  ]
   
DIFF_SLICE @
S>D
 D*
   
0 noop
2* GRAD_VAR +
@
S>D
 D*
   
 [ 56832 ,code 32767 ,code 56832 ,code 0 ,code  ]
 D/
   
 [ 56832 ,code 1 ,code 56832 ,code 0 ,code  ]
   
DIFF_SLICE @
S>D
 D*
   
0 noop
2* GRAD_VAR +
@
S>D
 D*
   
 [ 56832 ,code 32767 ,code 56832 ,code 0 ,code  ]
 D/
 D*
 D+
   
 [ 56832 ,code 500 ,code 56832 ,code 0 ,code  ]
 D+
   
 [ 56832 ,code 1000 ,code 56832 ,code 0 ,code  ]
 D/
TEMPL3 2!
TEMPL3 q2@
   
 [ 56832 ,code 63 ,code 56832 ,code 0 ,code  ]
 D*
   
 [ 56832 ,code 10 ,code 56832 ,code 0 ,code  ]
 D/
TEMPL3 2!
TEMPL3 q2@
   
TEMPL2 q2@
 D*
   
 [ 56832 ,code 1000 ,code 56832 ,code 0 ,code  ]
 D/
   
TEMPL1 q2@
 D*
   
 [ 56832 ,code 1000 ,code 56832 ,code 0 ,code  ]
 D/
TEMPL4 2!
[ 56832 ,code 8 ,code ] 15 far@
   
1 noop
 =
   
[ 56832 ,code 104 ,code ] 15 far@
   
1 noop
 =
 &&
IF
." Min Big delta = "
BIG_DELTA_MIN q2@
 D.
."  us, max Big delta = "
BIG_DELTA_MAX_4_GIVEN_TE q2@
 D.
."  us"
 CR
 CR
." DW grad: X="
DIFF_READ @
 .
." , Y="
DIFF_PHASE @
 .
." , Z="
DIFF_SLICE @
 .
."  DAC"
 CR
 CR
." b-value ~ "
TEMPL4 q2@
 D.
."  (s/mm^2);"
 CR
." DW grad array for this b-value:"
 CR
."  X="
DIFF_DIR_CNT @
   
3 noop
 [ 45207 ,code 48662 ,code ] swapdrop
2* DIFF_GRAD_DIR +
@
S>D
 D.
." , Y="
DIFF_DIR_CNT @
   
3 noop
 [ 45207 ,code 48662 ,code ] swapdrop
   
1 noop
 +
2* DIFF_GRAD_DIR +
@
S>D
 D.
." , Z="
DIFF_DIR_CNT @
   
3 noop
 [ 45207 ,code 48662 ,code ] swapdrop
   
2 noop
 +
2* DIFF_GRAD_DIR +
@
S>D
 D.
." ,"
 CR
THEN
[ 56832 ,code 8 ,code ] 15 far@
   
1 noop
 =
IF
." Minimum TE ("
ASYMM @
 .
 ." %"
."  readout asymmetry) = "
MIN_TE q2@
   
 [ 56832 ,code 1000 ,code 56832 ,code 0 ,code  ]
 D/
   
 [ 56832 ,code 1 ,code 56832 ,code 0 ,code  ]
 D+
DROP
 .
."  ms (="
MIN_TE q2@
 D.
."  us)"
 CR
." Echo-echo separation = "
LINE_TIME @
   
NO_SEGMENTS @
 [ 45207 ,code 48662 ,code ] swapdrop
 .
."  us "
 CR
THEN
DIFF_COMP @
   
DIFF_TRAMP @
   
2 noop
   
SM_DELTA @
 [ 45207 ,code 48662 ,code ] swapdrop
 +
 [ 45207 ,code 48662 ,code ] swapdrop
S>D
TR_MIN 2!
TR_MIN q2@
   
[ 56832 ,code 82 ,code ] 15 far@
S>D
30 noop
   
[ 56832 ,code 76 ,code ] 15 far@
 +
   
 [ 56832 ,code 40 ,code ]
 +
   
TRAMP @
 +
   
TRAMP @
 +
   
[ 56832 ,code 74 ,code ] 15 far@
 +
INTTOLONG
 D*
 D+
TR_MIN 2!
[ 56832 ,code 172 ,code ] 15 far@
   
[ 56832 ,code 82 ,code ] 15 far@
 &&
IF
TR_MIN q2@
   
 [ 56832 ,code 50 ,code ]
   
TRAMP @
 +
   
TRAMP @
 +
   
[ 56832 ,code 74 ,code ] 15 far@
 +
INTTOLONG
 D+
TR_MIN 2!
THEN
TR_MIN q2@
   
TRAMP @
   
TSEL90 @
   
2 noop
 /
 +
INTTOLONG
 D+
TR_MIN 2!
TR_MIN q2@
   
TE_US_LONG q2@
 D+
TR_MIN 2!
[ 56832 ,code 40 ,code ] 15 far@
   
TSEL_SAT @
 +
   
3 noop
   
TRAMP @
 [ 45207 ,code 48662 ,code ] swapdrop
 +
   
 [ 56832 ,code 520 ,code ]
 +
   
[ 56832 ,code 98 ,code ] 15 far@
 +
S>D
TEMPL1 2!
NO_PB @
   
[ 56832 ,code 96 ,code ] 15 far@
 [ 45207 ,code 48662 ,code ] swapdrop
INTTOLONG
   
TEMPL1 q2@
 D*
TEMPL1 2!
TR_MIN q2@
   
TEMPL1 q2@
 D+
TR_MIN 2!
TR_MIN q2@
   
 [ 56832 ,code 100 ,code 56832 ,code 0 ,code  ]
   
ASYMM @
INTTOLONG
 D+
   
TACQ q2@
 D*
   
 [ 56832 ,code 200 ,code 56832 ,code 0 ,code  ]
 D/
 D+
TR_MIN 2!
TR_MIN q2@
   
[ 56832 ,code 70 ,code ] 15 far@
   
10 noop
 /
INTTOLONG
 D+
TR_MIN 2!
NO_SEGMENTS @
   
1 noop
 >
IF
TR_MIN q2@
   
LINE_TIME @
   
NO_SEGMENTS @
 [ 45207 ,code 48662 ,code ] swapdrop
   
NO_SEGMENTS @
   
1 noop
 -
 /
S>D
 D+
TR_MIN 2!
THEN
TR_MIN q2@
   
TFILTER @
S>D
 D+
TR_MIN 2!
BLIP_ON @
   
0 noop
 =
IF
TR_MIN q2@
   
TRAMP @
S>D
 D+
TR_MIN 2!
THEN
TR_MIN q2@
   
GRAD_SPOIL_ON @
S>D
2 noop
   
TRAMP @
 [ 45207 ,code 48662 ,code ] swapdrop
   
CRUSH_TIME @
 +
INTTOLONG
 D*
 D+
TR_MIN 2!
TR_MIN q2@
   
 [ 56832 ,code 9930 ,code 56832 ,code 0 ,code  ]
 D+
TR_MIN 2!
[ 56832 ,code 190 ,code ] 15 far@
S>D
TSELMTCL q2@
 D*
   
[ 56832 ,code 190 ,code ] 15 far@
   
1 noop
 -
S>D
[ 56832 ,code 192 ,code ] 15 far@
INTTOLONG
 D*
   
 [ 56832 ,code 1000 ,code 56832 ,code 0 ,code  ]
 D*
 D+
   
[ 56832 ,code 200 ,code ] 15 far@
   
2 noop
   
TRAMP @
 [ 45207 ,code 48662 ,code ] swapdrop
 +
INTTOLONG
 D+
   
[ 56832 ,code 194 ,code ] 15 far@
INTTOLONG
   
 [ 56832 ,code 1000 ,code 56832 ,code 0 ,code  ]
 D*
 D+
TEMPL1 2!
[ 56832 ,code 188 ,code ] 15 far@
IF
TR_MIN q2@
   
TEMPL1 q2@
 D+
TR_MIN 2!
2 noop
   
TRAMP @
 [ 45207 ,code 48662 ,code ] swapdrop
   
[ 56832 ,code 200 ,code ] 15 far@
 +
   
 [ 56832 ,code 100 ,code ]
 +
INTER_CEST_CAL_MIN !
[ 56832 ,code 192 ,code ] 15 far@
S>D
INTER_CEST_CAL_MIN @
S>D
 [ 56832 ,code 1000 ,code 56832 ,code 0 ,code  ]
 D/
 D-
DROP
INTER_CEST_CAL !
INTER_CEST_CAL @
   
1 noop
 <
IF
." Inter-CEST delay too short, extend by "
INTER_CEST_CAL @
 0-
   
1 noop
 +
 .
."  ms"
 CR
."  "
                                      XGOTO 0
THEN
THEN
TR_MIN q2@
   
BATCH_SLICES @
INTTOLONG
 D*
TEMPL1 2!
TEMPL1 q2@
   
 [ 56832 ,code 1000 ,code ]
S>D
 D/
   
1 noop
S>D
 D+
DROP
TEMP !
[ 56832 ,code 8 ,code ] 15 far@
   
1 noop
 =
IF
." Minimum TR = "
TEMP @
 .
."  ms"
 CR
THEN
[ 56832 ,code 2 ,code ] 15 far@
S>D
 [ 56832 ,code 1000 ,code 56832 ,code 0 ,code  ]
 D*
   
BATCH_SLICES @
S>D
 D/
   
TR_MIN q2@
 D-
TEMPL3 2!
TEMPL3 q2@
   
0 noop
S>D
 D<
IF
." TR too short, increase to "
TEMP @
 .
."  ms"
 CR
."  "
BATCH_SLICES @
   
1 noop
 >
IF
." or decrease number of slices (batch) to "
[ 56832 ,code 2 ,code ] 15 far@
   
1 noop
 -
S>D
 [ 56832 ,code 1000 ,code 56832 ,code 0 ,code  ]
 D*
   
TR_MIN q2@
 D/
DROP
 .
 CR
THEN
                                      XGOTO 0
THEN
 [ 56832 ,code 27000 ,code ]
WAITTIMER
STARTTIMER
GS_COMP @
S>D
TEMPL1 2!
TEMPL1 q2@
   
[ 56832 ,code 48 ,code ] 15 far@
S>D
 D+
TEMPL1 2!
TEMPL1 q2@
   
DACMAXLONG q2@
 D+
   
0 noop
S>D
 D<
IF
." Reduce slice gradient compensation"
 CR
                                      XGOTO 0
THEN
TEMPL1 q2@
DROP
GS_RP !
GR_COMP @
S>D
TEMPL1 2!
GR_COMP @
   
[ 56832 ,code 46 ,code ] 15 far@
 +
S>D
TEMPL1 2!
TEMPL1 q2@
   
0 noop
2* KSPACE_CORR_FACTORS +
@
DIFF_READ @
 [ 56832 ,code 1000 ,code ]
 */
S>D
 D+
TEMPL1 2!
TEMPL1 q2@
   
1 noop
2* KSPACE_CORR_FACTORS +
@
DIFF_PHASE @
 [ 56832 ,code 1000 ,code ]
 */
S>D
 D+
TEMPL1 2!
TEMPL1 q2@
   
2 noop
2* KSPACE_CORR_FACTORS +
@
DIFF_SLICE @
 [ 56832 ,code 1000 ,code ]
 */
S>D
 D+
TEMPL1 2!
TEMPL1 q2@
   
DACMAXLONG q2@
 D+
   
0 noop
S>D
 D<
IF
." Reduce read gradient compensation"
 CR
                                      XGOTO 0
THEN
TEMPL1 q2@
DROP
GR_DP !
GP_INIT_VAR_RESCALE @
   
[ 56832 ,code 64 ,code ] 15 far@
 +
S>D
TEMPL1 2!
TEMPL1 q2@
   
DACMAXLONG q2@
 D+
   
0 noop
S>D
 D<
IF
." Reduce phase gradient compensation"
 CR
                                      XGOTO 0
THEN
GRAD_SPOIL_ON @
   
1 noop
 =
IF
0 noop
SP_GRAD_AMPR !
RNDCNT @
   
1 noop
 +
RNDCNT !
RNDCNT @
2* RND +
@
GRAD_SPOIL_AMP @
 [ 56832 ,code 2047 ,code ]
 */
SP_GRAD_AMPP !
RNDCNT @
   
1 noop
 +
RNDCNT !
RNDCNT @
2* RND +
@
GRAD_SPOIL_AMP @
 [ 56832 ,code 2047 ,code ]
 */
SP_GRAD_AMPS !
RNDCNT @
   
1 noop
 +
RNDCNT !
RNDCNT @
   
 [ 56832 ,code 128 ,code ]
 >
IF
0 noop
RNDCNT !
THEN
 ELSE
0 noop
SP_GRAD_AMPR !
0 noop
SP_GRAD_AMPP !
0 noop
SP_GRAD_AMPS !
THEN
GR_VAR @
GR_UNDERSAMPLE @
GR_OVERSAMPLE @
 */
[ 56832 ,code 94 ,code ] 15 far!
[ 56832 ,code 8 ,code ] 15 far@
IF
." Readout amplitude = "
[ 56832 ,code 94 ,code ] 15 far@
 .
 CR
THEN
VALIDATE @
   
1 noop
 =
IF
." Duration="
[ 56832 ,code 2 ,code ] 15 far@
   
NO_SEGMENTS @
 [ 45207 ,code 48662 ,code ] swapdrop
   
NO_SLICES @
   
BATCH_SLICES @
 /
 [ 45207 ,code 48662 ,code ] swapdrop
   
NO_AVERAGES @
 [ 45207 ,code 48662 ,code ] swapdrop
   
NO_EXPERIMENTS @
 [ 45207 ,code 48662 ,code ] swapdrop
 .
 CR
                                      XGOTO 0
THEN
GP_VAR_BLIP @
S>D
TEMPL1 2!
TEMPL1 q2@
   
TEMPL1 q2@
   
3 noop
2* FOV_SCALE_FACTORS +
@
INTTOLONG
 D*
   
DIFF_READ @
INTTOLONG
 D*
   
 [ 56832 ,code 0 ,code 56832 ,code 500 ,code  ]
 D/
 D+
TEMPL1 2!
TEMPL1 q2@
   
TEMPL1 q2@
   
4 noop
2* FOV_SCALE_FACTORS +
@
INTTOLONG
 D*
   
DIFF_PHASE @
INTTOLONG
 D*
   
 [ 56832 ,code 0 ,code 56832 ,code 500 ,code  ]
 D/
 D+
TEMPL1 2!
TEMPL1 q2@
   
TEMPL1 q2@
   
5 noop
2* FOV_SCALE_FACTORS +
@
INTTOLONG
 D*
   
DIFF_SLICE @
INTTOLONG
 D*
   
 [ 56832 ,code 0 ,code 56832 ,code 500 ,code  ]
 D/
 D+
TEMPL1 2!
TEMPL1 q2@
DROP
GP_VAR_BLIP1 !
23 noop
0 noop
0 noop
0 noop
CREATEMATRIXTEST
IF
                                      XGOTO 0
THEN
[ 56832 ,code 99 ,code ] us
29 noop
0 noop
0 noop
0 noop
CREATEMATRIXTEST
IF
                                      XGOTO 0
THEN
[ 56832 ,code 99 ,code ] us
1 noop
[ 56832 ,code 54 ,code ] 15 far@
   
GS_VAR_RESCALE @
 [ 45207 ,code 48662 ,code ] swapdrop
0 noop
0 noop
CREATEMATRIXTEST
IF
                                      XGOTO 0
THEN
[ 56832 ,code 99 ,code ] us
GY_MAT
0 noop
[ 56832 ,code 54 ,code ] 15 far@
   
GY_SLICE @
 [ 45207 ,code 48662 ,code ] swapdrop
0 noop
CREATEMATRIXTEST
IF
                                      XGOTO 0
THEN
[ 56832 ,code 99 ,code ] us
20 noop
0 noop
[ 56832 ,code 52 ,code ] 15 far@
   
GP_VAR_BLIP1 @
   
[ 56832 ,code 88 ,code ] 15 far@
 +
 [ 45207 ,code 48662 ,code ] swapdrop
[ 56832 ,code 50 ,code ] 15 far@
   
[ 56832 ,code 94 ,code ] 15 far@
 [ 45207 ,code 48662 ,code ] swapdrop
CREATEMATRIXTEST
IF
                                      XGOTO 0
THEN
[ 56832 ,code 99 ,code ] us
21 noop
DIFF_SLICE @
 0-
DIFF_PHASE @
 0-
DIFF_READ @
 0-
CREATEMATRIXTEST
IF
                                      XGOTO 0
THEN
[ 56832 ,code 99 ,code ] us
 [ 56832 ,code 277 ,code ]
DIFF_SLICE1 @
 0-
DIFF_PHASE1 @
 0-
DIFF_READ1 @
 0-
CREATEMATRIXTEST
IF
                                      XGOTO 0
THEN
[ 56832 ,code 99 ,code ] us
 [ 56832 ,code 44 ,code ]
SP_GRAD_AMPS @
SP_GRAD_AMPP @
SP_GRAD_AMPR @
CREATEMATRIXTEST
IF
                                      XGOTO 0
THEN
[ 56832 ,code 99 ,code ] us
6 noop
[ 56832 ,code 78 ,code ] 15 far@
 0-
[ 56832 ,code 78 ,code ] 15 far@
[ 56832 ,code 78 ,code ] 15 far@
 0-
CREATEMATRIXTEST
IF
                                      XGOTO 0
THEN
[ 56832 ,code 99 ,code ] us
 [ 56832 ,code 45 ,code ]
[ 56832 ,code 188 ,code ] 15 far@
 0-
   
[ 56832 ,code 202 ,code ] 15 far@
 [ 45207 ,code 48662 ,code ] swapdrop
[ 56832 ,code 188 ,code ] 15 far@
 0-
   
[ 56832 ,code 202 ,code ] 15 far@
 [ 45207 ,code 48662 ,code ] swapdrop
[ 56832 ,code 188 ,code ] 15 far@
 0-
   
[ 56832 ,code 202 ,code ] 15 far@
 [ 45207 ,code 48662 ,code ] swapdrop
CREATEMATRIXTEST
IF
                                      XGOTO 0
THEN
[ 56832 ,code 99 ,code ] us
0 noop
RET !
CURRENT_VIEW @
   
VIEWS_PER_SEG @
 /
CURRENT_SEGMENT !
CURRENT_SEGMENT @
   
20 noop
 <
   
ISSINGLEECHO @
 h0=
 &&
IF
CURRENT_SEGMENT @
2* GP_COMP_MS +
@
RET !
THEN
GP_VAR @
   
[ 56832 ,code 64 ,code ] 15 far@
 -
   
RET @
 -
   
CURRENT_SEGMENT @
   
GP_VAR_MU_COR @
 [ 45207 ,code 48662 ,code ] swapdrop
 -
TEMP !
TEMP @
   
3 noop
2* KSPACE_CORR_FACTORS +
@
DIFF_READ @
 [ 56832 ,code 1000 ,code ]
 */
 +
S>D
TEMPL1 2!
TEMPL1 q2@
   
4 noop
2* KSPACE_CORR_FACTORS +
@
DIFF_PHASE @
 [ 56832 ,code 1000 ,code ]
 */
S>D
 D+
TEMPL1 2!
TEMPL1 q2@
   
5 noop
2* KSPACE_CORR_FACTORS +
@
DIFF_SLICE @
 [ 56832 ,code 1000 ,code ]
 */
S>D
 D+
TEMPL1 2!
TEMPL1 q2@
   
DACMAXLONG q2@
 D+
   
0 noop
S>D
 D<
IF
." Reduce phase gradient compensation"
 CR
                                      XGOTO 0
THEN
TEMPL1 q2@
DROP
TEMP !
[ 56832 ,code 186 ,code ] 15 far@
IF
2 noop
   
TRAMP @
 [ 45207 ,code 48662 ,code ] swapdrop
INTTOLONG
   
GP_VAR_BLIP1 @
INTTOLONG
 D*
TEMPL1 2!
TRAMP @
   
[ 56832 ,code 148 ,code ] 15 far@
 +
INTTOLONG
   
TEMP @
INTTOLONG
 D*
TEMPL2 2!
TEMPL2 q2@
   
TEMPL1 q2@
 D-
TEMPL2 2!
TEMPL2 q2@
   
TRAMP @
   
[ 56832 ,code 148 ,code ] 15 far@
 +
S>D
 D/
TEMPL2 2!
TEMPL2 q2@
DROP
TEMP !
THEN
[ 56832 ,code 52 ,code ] 15 far@
 0-
   
TEMP @
 [ 45207 ,code 48662 ,code ] swapdrop
TEMP !
[ 56832 ,code 66 ,code ] 15 far@
   
1 noop
 =
IF
2 noop
0 noop
[ 56832 ,code 54 ,code ] 15 far@
   
GS_RP @
 [ 45207 ,code 48662 ,code ] swapdrop
   
TEMP @
 +
[ 56832 ,code 50 ,code ] 15 far@
 0-
   
GR_DP @
 [ 45207 ,code 48662 ,code ] swapdrop
CREATEMATRIXTEST
IF
                                      XGOTO 0
THEN
[ 56832 ,code 99 ,code ] us
THEN
[ 56832 ,code 66 ,code ] 15 far@
   
0 noop
 =
IF
2 noop
[ 56832 ,code 54 ,code ] 15 far@
   
GS_RP @
 [ 45207 ,code 48662 ,code ] swapdrop
TEMP @
[ 56832 ,code 50 ,code ] 15 far@
 0-
   
GR_DP @
 [ 45207 ,code 48662 ,code ] swapdrop
CREATEMATRIXTEST
IF
                                      XGOTO 0
THEN
[ 56832 ,code 99 ,code ] us
THEN
 [ 56832 ,code 298 ,code ]
[ 56832 ,code 96 ,code ] 15 far@
   
[ 56832 ,code 42 ,code ] 15 far@
 [ 45207 ,code 48662 ,code ] swapdrop
[ 56832 ,code 96 ,code ] 15 far@
   
[ 56832 ,code 42 ,code ] 15 far@
 [ 45207 ,code 48662 ,code ] swapdrop
[ 56832 ,code 96 ,code ] 15 far@
   
[ 56832 ,code 42 ,code ] 15 far@
 [ 45207 ,code 48662 ,code ] swapdrop
CREATEMATRIXTEST
IF
                                      XGOTO 0
THEN
[ 56832 ,code 99 ,code ] us
NO_ACQ @
PHASE_CYCLE @
AQPHASE
   
DEG_90 @
 [ 45207 ,code 48662 ,code ] swapdrop
   
DEG_90 @
 +
PHASE_90 !
0 noop
PHASE_180 !
0 noop
[ 56832 ,code 14 ,code ] 15 far!
[ 56832 ,code 0 ,code ] 15 far@
   
0 noop
 >
IF
4 noop
[ 56832 ,code 14 ,code ] 15 far!
THEN
PHASE_90 @
PHASE
DISAQU_CNT @
   
NO_DISAQU @
 <
IF
1 noop
DUMMY_CYCLES
 ELSE
0 noop
DUMMY_CYCLES
THEN
0 noop
DELAY_LINE !
NO_SEGMENTS @
   
1 noop
 >
   
ISSINGLEECHO @
 h0=
 &&
IF
LINE_TIME @
   
CURRENT_SEGMENT @
 [ 45207 ,code 48662 ,code ] swapdrop
   
NO_SEGMENTS @
   
1 noop
 -
 /
DELAY_LINE !
THEN
 [ 56832 ,code -31036 ,code 56832 ,code 0 ,code  ]
DROP
WAITTIMER
HOSTREQUEST
TIME !
RESYNC
[ 56832 ,code 188 ,code ] 15 far@
IF
0 noop
CEST_COUNT !
LABEL 12
MTC_LIST @
 [ 56832 ,code 546 ,code ]
MR3040_SETLIST
 [ 56832 ,code 45 ,code ]
MR3040_SELECTMATRIX
5 noop
FREQUENCY_BUFFER
RESET_FREQUENCY
[ 56832 ,code 178 ,code ] 15 far@
   
0 noop
 >
IF
[ 56832 ,code 180 ,code ] 15 far@
USEROUT
THEN
MTC_GAUSSIAN @
IF
 [ 56832 ,code 100 ,code ]
   
22 noop
   
WARMUP @
 +
 -
TEMP_MAC !
TEMP_MAC @
 2- us 0.7us
[ 56832 ,code 206 ,code ] 15 far@
0 noop
MTC_RFNUM @
2* RBD +
@
SET_BOARD_MULTIPLIERS
MTC_RFNUM @
2* RAD +
@
MTC_RFNUM @
2* RBD +
@
   
4 noop
 +
SET3031ADDRESS
MTC_RFNUM @
2* RWT +
@
MTC_RFNUM @
2* RBD +
@
   
4 noop
 +
SET3031WAITS
MTC_RFNUM @
2* RBD +
@
   
4 noop
 +
APPEND_BOARDS_READY
0 noop
RFAMPON
WARMUP @
 2- us 0.7us
[ 56832 ,code 14 ,code ] 15 far@
RFON
MR3031_GO
[ 56832 ,code 198 ,code ] 15 far@
ms
0 noop
RFON
 ELSE
0 noop
0 noop
 [ 56832 ,code -232 ,code ]
Set_board_Multipliers
[ 56832 ,code 206 ,code ] 15 far@
0 noop
 [ 56832 ,code -240 ,code ]
Set_board_Multipliers
0 noop
20 noop
 [ 56832 ,code -236 ,code ]
 [ 56832 ,code -228 ,code ]
Set_addr_and_waits
 [ 56832 ,code -236 ,code ]
Append_Boards_Ready
 [ 56832 ,code -228 ,code ]
Append_Boards_Ready
0 noop
RFAMPON
WARMUP @
 2- us 0.7us
[ 56832 ,code 14 ,code ] 15 far@
RFON
MR3031_GO
[ 56832 ,code 198 ,code ] 15 far@
ms
RFOFF
0 noop
0 noop
 [ 56832 ,code -232 ,code ]
Set_board_Multipliers
0 noop
0 noop
 [ 56832 ,code -240 ,code ]
Set_board_Multipliers
8 noop
20 noop
 [ 56832 ,code -236 ,code ]
 [ 56832 ,code -228 ,code ]
Set_addr_and_waits
 [ 56832 ,code -236 ,code ]
Append_Boards_Ready
 [ 56832 ,code -228 ,code ]
Append_Boards_Ready
MR3031_GO
THEN
[ 56832 ,code 99 ,code ] us
[ 56832 ,code 178 ,code ] 15 far@
   
0 noop
 >
IF
[ 56832 ,code 182 ,code ] 15 far@
USEROUT
THEN
CLOCK @
MR3040_CLOCK
 [ 56832 ,code 546 ,code ]
MR3040_START
TRAMP @
 2- us 0.7us
[ 56832 ,code 200 ,code ] 15 far@
3- us 0.9us
 [ 56832 ,code 546 ,code ]
MR3040_CONTINUE
STARTTIMER
TRAMP @
   
10 noop
 [ 45207 ,code 48662 ,code ] swapdrop
RET !
0 noop
FREQUENCY_BUFFER
RESET_FREQUENCY
CEST_COUNT @
   
1 noop
 +
CEST_COUNT !
RET @
WAITTIMER
CEST_COUNT @
   
[ 56832 ,code 190 ,code ] 15 far@
 <
IF
INTER_CEST_CAL @
0.8us ms
XGOTO 12
THEN
[ 56832 ,code 194 ,code ] 15 far@
   
0 noop
 >
IF
[ 56832 ,code 194 ,code ] 15 far@
ms
THEN
THEN
[ 56832 ,code 96 ,code ] 15 far@
   
NO_PB @
   
0 noop
 >
 &&
IF
0 noop
PB_INDEX !
BEGIN
PB_INDEX @
2* PB_ON +
@
   
1 noop
 =
IF
STARTTIMER
PB_INDEX @
2* PB_CHANNEL +
@
SAT_CHANNEL !
PB_INDEX @
2* PB_GS_SAT +
@
GS_SAT !
 [ 56832 ,code 42 ,code ]
[ 56832 ,code 96 ,code ] 15 far@
   
GS_SAT @
 [ 45207 ,code 48662 ,code ] swapdrop
[ 56832 ,code 96 ,code ] 15 far@
   
GS_SAT @
 [ 45207 ,code 48662 ,code ] swapdrop
[ 56832 ,code 96 ,code ] 15 far@
   
GS_SAT @
 [ 45207 ,code 48662 ,code ] swapdrop
CREATEMATRIXTEST
IF
                                      XGOTO 0
THEN
[ 56832 ,code 99 ,code ] us
SAT_LIST @
SAT_CHANNEL @
MR3040_SETLIST
 [ 56832 ,code 42 ,code ]
MR3040_SELECTMATRIX
CLOCK @
MR3040_CLOCK
5 noop
FREQUENCY_BUFFER
[ 56832 ,code 24 ,code ] 15 far@
[ 56832 ,code 26 ,code ] 15 far@
   
PB_INDEX @
2* PB_KHZ +
@
 +
[ 56832 ,code 28 ,code ] 15 far@
   
PB_INDEX @
2* PB_HZ +
@
 +
[ 56832 ,code 30 ,code ] 15 far@
FREQUENCY
PB_INDEX @
2* PB_FREQ +
@
OFFSET_FREQUENCY
RESET_FREQUENCY
 [ 56832 ,code 5200 ,code ]
WAITTIMER
SAT_CHANNEL @
MR3040_START
[ 56832 ,code 178 ,code ] 15 far@
   
0 noop
 >
IF
[ 56832 ,code 180 ,code ] 15 far@
USEROUT
THEN
[ 56832 ,code 44 ,code ] 15 far@
0 noop
RFNUM_SAT @
2* RBD +
@
SET_BOARD_MULTIPLIERS
RFNUM_SAT @
2* RAD +
@
RFNUM_SAT @
2* RBD +
@
   
4 noop
 +
SET3031ADDRESS
RFNUM_SAT @
2* RWT +
@
RFNUM_SAT @
2* RBD +
@
   
4 noop
 +
SET3031WAITS
RFNUM_SAT @
2* RBD +
@
   
4 noop
 +
APPEND_BOARDS_READY
0 noop
RFAMPON
[ 56832 ,code 14 ,code ] 15 far@
RFON
MR3031_GO
TSEL_SAT @
   
3 noop
 -
TEMP_MAC !
TEMP_MAC @
 2- us 0.7us
0 noop
RFON
SAT_CHANNEL @
MR3040_CONTINUE
TRAMP @
 2- us 0.7us
[ 56832 ,code 40 ,code ] 15 far@
3- us 0.9us
SAT_CHANNEL @
MR3040_CONTINUE
[ 56832 ,code 178 ,code ] 15 far@
   
0 noop
 >
IF
[ 56832 ,code 182 ,code ] 15 far@
USEROUT
THEN
STARTTIMER
TRAMP @
   
10 noop
 [ 45207 ,code 48662 ,code ] swapdrop
RET !
0 noop
FREQUENCY_BUFFER
RESET_FREQUENCY
RET @
WAITTIMER
[ 56832 ,code 98 ,code ] 15 far@
3- us 0.9us
THEN
PB_INDEX @
   
1 noop
 +
PB_INDEX !
PB_INDEX @
   
6 noop
 =
 UNTIL
THEN
[ 56832 ,code 82 ,code ] 15 far@
IF
STARTTIMER
4 noop
FREQUENCY_BUFFER
RESET_FREQUENCY
 [ 56832 ,code 300 ,code ]
WAITTIMER
[ 56832 ,code 172 ,code ] 15 far@
IF
STARTTIMER
CHESS_LIST_NEG @
 [ 56832 ,code 512 ,code ]
MR3040_SETLIST
6 noop
MR3040_SELECTMATRIX
CLOCK @
MR3040_CLOCK
 [ 56832 ,code 500 ,code ]
WAITTIMER
 [ 56832 ,code 512 ,code ]
MR3040_START
TRAMP @
 2- us 0.7us
[ 56832 ,code 74 ,code ] 15 far@
3- us 0.9us
TRAMP @
 2- us 0.7us
THEN
[ 56832 ,code 178 ,code ] 15 far@
   
0 noop
 >
IF
[ 56832 ,code 180 ,code ] 15 far@
USEROUT
THEN
0 noop
0 noop
 [ 56832 ,code -232 ,code ]
Set_board_Multipliers
[ 56832 ,code 84 ,code ] 15 far@
0 noop
 [ 56832 ,code -240 ,code ]
Set_board_Multipliers
0 noop
20 noop
 [ 56832 ,code -236 ,code ]
 [ 56832 ,code -228 ,code ]
Set_addr_and_waits
 [ 56832 ,code -236 ,code ]
Append_Boards_Ready
 [ 56832 ,code -228 ,code ]
Append_Boards_Ready
0 noop
RFAMPON
WARMUP @
   
10 noop
 >
IF
WARMUP @
 2- us 0.7us
THEN
4 noop
RFON
[ 56832 ,code 39 ,code ] us
MR3031_GO
STARTTIMER
CHESS_LIST @
 [ 56832 ,code 512 ,code ]
MR3040_SETLIST
6 noop
MR3040_SELECTMATRIX
CLOCK @
MR3040_CLOCK
[ 56832 ,code 76 ,code ] 15 far@
   
 [ 56832 ,code 50 ,code ]
 -
RET !
 [ 56832 ,code 500 ,code ]
WAITTIMER
RET @
 2- us 0.7us
RFOFF
0 noop
0 noop
 [ 56832 ,code -232 ,code ]
Set_board_Multipliers
0 noop
0 noop
 [ 56832 ,code -240 ,code ]
Set_board_Multipliers
8 noop
20 noop
 [ 56832 ,code -236 ,code ]
 [ 56832 ,code -228 ,code ]
Set_addr_and_waits
 [ 56832 ,code -236 ,code ]
Append_Boards_Ready
 [ 56832 ,code -228 ,code ]
Append_Boards_Ready
MR3031_GO
[ 56832 ,code 178 ,code ] 15 far@
   
0 noop
 >
IF
[ 56832 ,code 182 ,code ] 15 far@
USEROUT
THEN
 [ 56832 ,code 512 ,code ]
MR3040_START
STARTTIMER
TRAMP @
   
10 noop
 [ 45207 ,code 48662 ,code ] swapdrop
RET !
RET @
WAITTIMER
[ 56832 ,code 74 ,code ] 15 far@
3- us 0.9us
TRAMP @
 2- us 0.7us
THEN
GRAD_SPOIL_ON @
   
1 noop
 =
   
[ 56832 ,code 174 ,code ] 15 far@
   
0 noop
 =
 &&
IF
SLICE_LIST @
 [ 56832 ,code 546 ,code ]
MR3040_SETLIST
 [ 56832 ,code 44 ,code ]
MR3040_SELECTMATRIX
GRAD_SPOIL_ON @
   
1 noop
 =
IF
 [ 56832 ,code 546 ,code ]
MR3040_START
THEN
TRAMP @
 2- us 0.7us
CRUSH_TIME @
 2- us 0.7us
 [ 56832 ,code 546 ,code ]
MR3040_CONTINUE
TRAMP @
 2- us 0.7us
THEN
[ 56832 ,code 66 ,code ] 15 far@
   
1 noop
 =
IF
 [ 56832 ,code 32 ,code ]
CHANNEL1 !
GY_MAT
MAT1 !
0 noop
BUFFER1 !
 ELSE
 [ 56832 ,code 512 ,code ]
CHANNEL1 !
1 noop
MAT1 !
3 noop
BUFFER1 !
THEN
CLOCK @
MR3040_CLOCK
SLICE_LIST @
CHANNEL1 @
MR3040_SETLIST
[ 56832 ,code 66 ,code ] 15 far@
   
1 noop
 =
IF
ZERO_LIST @
 [ 56832 ,code 512 ,code ]
MR3040_SETLIST
THEN
MAT1 @
MR3040_SELECTMATRIX
CHANNEL1 @
MR3040_START
STARTTIMER
BUFFER1 @
FREQUENCY_BUFFER
RESET_FREQUENCY
[ 56832 ,code 56 ,code ] 15 far@
0 noop
RFNUM @
2* RBD +
@
SET_BOARD_MULTIPLIERS
RFNUM @
2* RAD +
@
RFNUM @
2* RBD +
@
   
4 noop
 +
SET3031ADDRESS
RFNUM @
2* RWT +
@
RFNUM @
2* RBD +
@
   
4 noop
 +
SET3031WAITS
RFNUM @
2* RBD +
@
   
4 noop
 +
APPEND_BOARDS_READY
TRAMP @
   
[ 56832 ,code 140 ,code ] 15 far@
 +
   
[ 56832 ,code 142 ,code ] 15 far@
 -
TEMP_MAC !
TEMP_MAC @
   
10 noop
 [ 45207 ,code 48662 ,code ] swapdrop
TEMP_MAC !
[ 56832 ,code 142 ,code ] 15 far@
   
12 noop
 -
TEMP !
TEMP_MAC @
WAITTIMER
[ 56832 ,code 178 ,code ] 15 far@
   
0 noop
 >
IF
[ 56832 ,code 180 ,code ] 15 far@
USEROUT
THEN
0 noop
RFAMPON
[ 56832 ,code 14 ,code ] 15 far@
RFON
TEMP @
 2- us 0.7us
MR3031_GO
STARTTIMER
FOV_PHASE_DEG @
   
[ 56832 ,code 110 ,code ] 15 far@
 +
INTTOLONG
   
CURRENT_SEGMENT @
   
NO_SEGMENTS @
   
TEMP @
 [ 45207 ,code 48662 ,code ] swapdrop
 +
INTTOLONG
 D*
TEMPL1 2!
TEMPL1 q2@
   
DEG_360 @
S>D
 D/REM
DROP
PHASE_REC !
PHASE_REC @
RPHASE
TSEL90 @
   
[ 56832 ,code 140 ,code ] 15 far@
 -
INTTOLONG
   
10 noop
S>D
 D*
TEMPL1 2!
TEMPL1 q2@
DROP
WAITTIMER
CHANNEL1 @
MR3040_CONTINUE
STARTTIMER
[ 56832 ,code 140 ,code ] 15 far@
   
10 noop
 [ 45207 ,code 48662 ,code ] swapdrop
RET !
RET @
WAITTIMER
0 noop
RFON
[ 56832 ,code 178 ,code ] 15 far@
   
0 noop
 >
IF
[ 56832 ,code 182 ,code ] 15 far@
USEROUT
THEN
TRAMP @
   
10 noop
 [ 45207 ,code 48662 ,code ] swapdrop
RET !
RET @
WAITTIMER
[ 56832 ,code 66 ,code ] 15 far@
   
0 noop
 =
IF
SLICE_LIST_RP @
 [ 56832 ,code 512 ,code ]
MR3040_SETLIST
THEN
[ 56832 ,code 92 ,code ] 15 far@
IF
PHASE_LIST_DP @
 [ 56832 ,code 32 ,code ]
MR3040_SETLIST
READ_LIST_DP @
2 noop
MR3040_SETLIST
 ELSE
ZERO_LIST @
 [ 56832 ,code 32 ,code ]
MR3040_SETLIST
ZERO_LIST @
2 noop
MR3040_SETLIST
THEN
2 noop
MR3040_SELECTMATRIX
[ 56832 ,code 92 ,code ] 15 far@
IF
 [ 56832 ,code 512 ,code ]
MR3040_START
TE_DELAY_GRADIENT_ECHO q2@
   
26 noop
S>D
 D>
IF
TE_DELAY_GRADIENT_ECHO q2@
DELAY32
THEN
                                      XGOTO 13
THEN
 [ 56832 ,code 546 ,code ]
MR3040_START
STARTTIMER
[ 56832 ,code 146 ,code ] 15 far@
   
10 noop
 [ 45207 ,code 48662 ,code ] swapdrop
   
TRAMP @
   
20 noop
 [ 45207 ,code 48662 ,code ] swapdrop
 +
RET !
3 noop
FREQUENCY_BUFFER
RESET_FREQUENCY
PHASE_180 @
PHASE
RET @
WAITTIMER
EXTRA_TE_US q2@
   
25 noop
S>D
 D>
IF
EXTRA_TE_US q2@
DELAY32
THEN
[ 56832 ,code 104 ,code ] 15 far@
   
0 noop
 >
IF
DIFF_CLOCK @
MR3040_CLOCK
21 noop
MR3040_SELECTMATRIX
DIFF_LIST @
 [ 56832 ,code 546 ,code ]
MR3040_SETLIST
 [ 56832 ,code 546 ,code ]
MR3040_START
[ 56832 ,code 106 ,code ] 15 far@
   
0 noop
 >
IF
SM_DELTA1 @
 2- us 0.7us
 [ 56832 ,code 546 ,code ]
MR3040_CONTINUE
DIFF_TRAMP @
 2- us 0.7us
THEN
SM_DELTA @
 2- us 0.7us
 [ 56832 ,code 546 ,code ]
MR3040_CONTINUE
DIFF_TRAMP @
 2- us 0.7us
EXTRA_DELTA_US q2@
   
25 noop
S>D
 D>
IF
EXTRA_DELTA_US q2@
DELAY32
THEN
THEN
CLOCK @
MR3040_CLOCK
SLICE_LIST @
 [ 56832 ,code 512 ,code ]
MR3040_SETLIST
1 noop
MR3040_SELECTMATRIX
 [ 56832 ,code 512 ,code ]
MR3040_START
STARTTIMER
[ 56832 ,code 58 ,code ] 15 far@
0 noop
RFNUM @
2* RBD +
@
SET_BOARD_MULTIPLIERS
RFNUM @
2* RAD +
@
RFNUM @
2* RBD +
@
   
4 noop
 +
SET3031ADDRESS
RFNUM @
2* RWT +
@
RFNUM @
2* RBD +
@
   
4 noop
 +
SET3031WAITS
RFNUM @
2* RBD +
@
   
4 noop
 +
APPEND_BOARDS_READY
[ 56832 ,code 142 ,code ] 15 far@
   
12 noop
 -
TEMP !
TEMP_MAC @
WAITTIMER
[ 56832 ,code 114 ,code ] 15 far@
   
10 noop
 >
IF
[ 56832 ,code 114 ,code ] 15 far@
3- us 0.9us
THEN
[ 56832 ,code 178 ,code ] 15 far@
   
0 noop
 >
IF
[ 56832 ,code 180 ,code ] 15 far@
USEROUT
THEN
0 noop
RFAMPON
[ 56832 ,code 14 ,code ] 15 far@
RFON
TEMP @
 2- us 0.7us
MR3031_GO
STARTTIMER
TSEL180 @
   
[ 56832 ,code 140 ,code ] 15 far@
 -
INTTOLONG
   
10 noop
S>D
 D*
TEMPL1 2!
TEMPL1 q2@
DROP
WAITTIMER
[ 56832 ,code 114 ,code ] 15 far@
   
10 noop
 >
IF
[ 56832 ,code 114 ,code ] 15 far@
3- us 0.9us
THEN
 [ 56832 ,code 512 ,code ]
MR3040_CONTINUE
STARTTIMER
[ 56832 ,code 140 ,code ] 15 far@
   
10 noop
 [ 45207 ,code 48662 ,code ] swapdrop
RET !
20 noop
   
TRAMP @
 [ 45207 ,code 48662 ,code ] swapdrop
   
10 noop
   
TREF @
 [ 45207 ,code 48662 ,code ] swapdrop
 +
CCH1 !
TRAMP @
   
10 noop
 [ 45207 ,code 48662 ,code ] swapdrop
TEMP !
RET @
WAITTIMER
0 noop
RFON
[ 56832 ,code 178 ,code ] 15 far@
   
0 noop
 >
IF
[ 56832 ,code 182 ,code ] 15 far@
USEROUT
THEN
TEMP @
WAITTIMER
[ 56832 ,code 104 ,code ] 15 far@
   
0 noop
 >
IF
EXTRA_DELTA2_US q2@
   
25 noop
S>D
 D>
IF
EXTRA_DELTA2_US q2@
DELAY32
THEN
DIFF_CLOCK @
MR3040_CLOCK
21 noop
MR3040_SELECTMATRIX
[ 56832 ,code 106 ,code ] 15 far@
   
0 noop
 =
IF
DIFF_LIST @
 [ 56832 ,code 546 ,code ]
MR3040_SETLIST
 [ 56832 ,code 546 ,code ]
MR3040_START
SM_DELTA @
 2- us 0.7us
 [ 56832 ,code 546 ,code ]
MR3040_CONTINUE
 ELSE
DIFF_LIST2 @
 [ 56832 ,code 546 ,code ]
MR3040_SETLIST
 [ 56832 ,code 546 ,code ]
MR3040_START
SM_DELTA @
 2- us 0.7us
 [ 56832 ,code 546 ,code ]
MR3040_CONTINUE
DIFF_TRAMP @
 2- us 0.7us
SM_DELTA1 @
 2- us 0.7us
 [ 56832 ,code 546 ,code ]
MR3040_CONTINUE
THEN
DIFF_TRAMP @
 2- us 0.7us
THEN
STARTTIMER
1 noop
FREQUENCY_BUFFER
RESET_FREQUENCY
 [ 56832 ,code 350 ,code ]
WAITTIMER
EXTRA_TE2_US q2@
   
25 noop
S>D
 D>
IF
EXTRA_TE2_US q2@
DELAY32
THEN
CLOCK @
MR3040_CLOCK
PHASE_LIST_DP @
 [ 56832 ,code 32 ,code ]
MR3040_SETLIST
READ_LIST_DP @
2 noop
MR3040_SETLIST
ZERO_LIST @
 [ 56832 ,code 512 ,code ]
MR3040_SETLIST
DELAY_LINE @
   
10 noop
 >
IF
DELAY_LINE @
 2- us 0.7us
THEN
2 noop
MR3040_SELECTMATRIX
 [ 56832 ,code 546 ,code ]
MR3040_START
STARTTIMER
CCH1 @
WAITTIMER
LABEL 13
[ 56832 ,code 92 ,code ] 15 far@
IF
STARTTIMER
1 noop
FREQUENCY_BUFFER
RESET_FREQUENCY
 [ 56832 ,code 350 ,code ]
WAITTIMER
DELAY_LINE @
   
10 noop
 >
IF
DELAY_LINE @
 2- us 0.7us
THEN
 [ 56832 ,code 34 ,code ]
MR3040_START
TRAMP @
   
20 noop
 [ 45207 ,code 48662 ,code ] swapdrop
RET !
TRAMP @
 2- us 0.7us
TREF @
 2- us 0.7us
TRAMP @
 2- us 0.7us
THEN
 [ 56832 ,code 43 ,code ]
MR3040_SELECTMATRIX
READ_LIST_EPI @
2 noop
MR3040_SETLIST
ISSINGLEECHO @
   
0 noop
 =
IF
PHASE_LIST_EPI @
 [ 56832 ,code 32 ,code ]
MR3040_SETLIST
THEN
20 noop
MR3040_SELECTMATRIX
VIEWS_PER_SEG @
   
1 noop
 -
CNT !
LINE_TIME @
   
NO_SEGMENTS @
 [ 45207 ,code 48662 ,code ] swapdrop
   
10 noop
 [ 45207 ,code 48662 ,code ] swapdrop
RET !
ISSINGLEECHO @
IF
2 noop
MR3040_START
TRAMP @
 2- us 0.7us
[ 56832 ,code 70 ,code ] 15 far@
   
0 noop
 >
IF
[ 56832 ,code 70 ,code ] 15 far@
FOR
NOOP
 NEXT
THEN
[ 56832 ,code 140 ,code ] 15 far@
   
10 noop
 >
IF
[ 56832 ,code 140 ,code ] 15 far@
3- us 0.9us
THEN
SAMPLE_PERIOD @
NO_SAMPLES @
ACQUIRE
 ELSE
0 noop
TEMP !
 [ 56832 ,code 34 ,code ]
MR3040_START
[ 56832 ,code 70 ,code ] 15 far@
PSD1 !
CNT @
FOR
ACQTRAIN @
   
1 noop
 =
IF
STARTTIMER
THEN
PSD1 @
FOR
NOOP
 NEXT
[ 56832 ,code 140 ,code ] 15 far@
   
10 noop
 >
IF
[ 56832 ,code 140 ,code ] 15 far@
3- us 0.9us
THEN
SAMPLE_PERIOD @
NO_SAMPLES @
ACQUIRE
TEMP @
   
1 noop
 +
TEMP !
FOV_PHASE_DEG @
   
[ 56832 ,code 110 ,code ] 15 far@
 +
INTTOLONG
   
CURRENT_SEGMENT @
   
NO_SEGMENTS @
   
TEMP @
 [ 45207 ,code 48662 ,code ] swapdrop
 +
INTTOLONG
 D*
TEMPL1 2!
TEMPL1 q2@
   
DEG_360 @
S>D
 D/REM
DROP
PHASE_REC !
PHASE_REC @
RPHASE
PSD1 @
   
[ 56832 ,code 108 ,code ] 15 far@
 -
PSD1 !
ACQTRAIN @
   
1 noop
 =
IF
RET @
WAITTIMER
THEN
 NEXT
THEN
BLIP_ON @
   
0 noop
 =
IF
ISSINGLEECHO @
 h0=
IF
 [ 56832 ,code 32 ,code ]
MR3040_CONTINUE
THEN
TRAMP @
 2- us 0.7us
THEN
GRAD_SPOIL_ON @
   
1 noop
 =
   
[ 56832 ,code 174 ,code ] 15 far@
   
1 noop
 =
 &&
IF
SLICE_LIST @
 [ 56832 ,code 546 ,code ]
MR3040_SETLIST
 [ 56832 ,code 44 ,code ]
MR3040_SELECTMATRIX
GRAD_SPOIL_ON @
   
1 noop
 =
IF
 [ 56832 ,code 546 ,code ]
MR3040_START
THEN
TRAMP @
 2- us 0.7us
CRUSH_TIME @
 2- us 0.7us
 [ 56832 ,code 546 ,code ]
MR3040_CONTINUE
TRAMP @
 2- us 0.7us
THEN
0 noop
S>D
TR_EXTEND_US 2!
[ 56832 ,code 34 ,code ] 15 far@
   
0 noop
 =
IF
TIME @
   
10 noop
 >
IF
0 noop
TIME !
THEN
[ 56832 ,code 72 ,code ] 15 far@
   
0 noop
 =
IF
 [ 56832 ,code 1000 ,code 56832 ,code 0 ,code  ]
   
[ 56832 ,code 2 ,code ] 15 far@
INTTOLONG
 D*
   
BATCH_SLICES @
S>D
 D/
   
TR_MIN q2@
 D-
   
 [ 56832 ,code 1000 ,code 56832 ,code 0 ,code  ]
   
TIME @
S>D
 D*
 D-
TR_EXTEND_US 2!
 ELSE
CURRENT_SLICE @
   
SLICE_BATCH_START @
   
BATCH_SLICES @
 +
 =
IF
 [ 56832 ,code 1000 ,code 56832 ,code 0 ,code  ]
   
[ 56832 ,code 2 ,code ] 15 far@
INTTOLONG
 D*
   
TR_MIN q2@
   
BATCH_SLICES @
S>D
 D*
 D-
TR_EXTEND_US 2!
THEN
THEN
TR_EXTEND_US q2@
   
 [ 56832 ,code 10 ,code 56832 ,code 0 ,code  ]
 D*
TR_EXTEND_US 2!
THEN
TR_EXTEND_US q2@
   
0 noop
S>D
 D>
IF
TR_EXTEND_US q2@
DELAY32
THEN
STARTTIMER
NO_ACQ @
   
1 noop
 +
NO_ACQ !
SLICE_AV @
   
1 noop
 +
SLICE_AV !
SLICE_AV @
   
SLICE_BLOCK @
 <
IF
XGOTO 11
THEN
CURRENT_SLICE @
   
SLICE_BATCH_START @
   
BATCH_SLICES @
 +
 <
IF
XGOTO 10
THEN
DISAQU_CNT @
   
1 noop
 +
DISAQU_CNT !
DISAQU_CNT @
   
NO_DISAQU @
 > NOT
IF
0 noop
[ 56832 ,code 162 ,code ] 15 far!
XGOTO 3
THEN
VIEW_AV @
   
SLICE_BLOCK @
 +
VIEW_AV !
VIEW_AV @
   
VIEW_BLOCK @
 <
IF
XGOTO 9
THEN
CURRENT_VIEW @
   
VIEWS_PER_SEG @
 +
CURRENT_VIEW !
CURRENT_VIEW @
   
NO_VIEWS @
 <
IF
XGOTO 8
THEN
SLICE_BATCH_START @
   
BATCH_SLICES @
 +
SLICE_BATCH_START !
SLICE_BATCH_START @
   
NO_SLICES @
 <
IF
XGOTO 7
THEN
EXPERIMENT_DELAY @
   
0 noop
 >
IF
EXPERIMENT_DELAY @
0.8us ms
THEN
[ 56832 ,code 166 ,code ] 15 far@
   
1 noop
 +
[ 56832 ,code 166 ,code ] 15 far!
[ 56832 ,code 166 ,code ] 15 far@
   
[ 56832 ,code 170 ,code ] 15 far@
   
1 noop
 +
 <
IF
XGOTO 6
THEN
EXPT @
   
1 noop
 +
   
[ 56832 ,code 170 ,code ] 15 far@
 +
EXPT !
[ 56832 ,code 158 ,code ] 15 far@
IF
XGOTO 5
THEN
B_STEP_CNT @
   
1 noop
 +
B_STEP_CNT !
B_STEP_CNT @
   
NO_B_STEPS @
 <
IF
XGOTO 4
THEN
EXPT @
   
NO_EXPERIMENTS @
 <
IF
XGOTO 3
THEN
IMAGE_AV @
   
VIEW_BLOCK @
 +
IMAGE_AV !
IMAGE_AV @
   
NO_AVERAGES @
 <
IF
XGOTO 2
THEN
LABEL 0
 ;
