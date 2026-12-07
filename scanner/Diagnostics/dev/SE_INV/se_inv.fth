decimal
\ only forth also library definitions
\ lib-init
6      createlabels
\ PLATFORM: EVO
\ MR3031_PF1 FILE:c:\smis\seqlib\RFstd.seq
\ MR3031_PF1 FILE:C:\Diagnostics\dev\SE_INV\RFstd_inv.seq
\ IMAGE SEQUENCE FILE:c:\smis\seqlib\g3040_15.seq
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
VARIABLE JUMP
VARIABLE ECHO_CNT
VARIABLE SAMPLE_PERIOD
VARIABLE NO_SAMPLES
VARIABLE NO_DISCARD
VARIABLE TDISCARD
VARIABLE VIEW_BLOCK
VARIABLE VIEW_AV
VARIABLE VIEWS_PER_SEG
VARIABLE SLICE_BLOCK
VARIABLE SLICE_AV
VARIABLE PHASE_CYCLE
VARIABLE NO_ACQ
VARIABLE DC_SHFT
\ COMMON OBS_MOD_LEVEL 0 f
VARIABLE TEMP_MAC
2VARIABLE TEMP_MAC_LONG
VARIABLE FAST_FILTERS
VARIABLE TEXTRA
VARIABLE TE_MS_2
VARIABLE TE_US_2
VARIABLE ASYMM
VARIABLE DEL1
VARIABLE GROUP_DELAY
VARIABLE TRMIN
VARIABLE CLOCK
VARIABLE TFILTER 373 TFILTER !
VARIABLE TREF
VARIABLE TIME
VARIABLE TR_EXTEND
VARIABLE TR_MS
VARIABLE TR_US
VARIABLE TE_MS
VARIABLE TE_US
VARIABLE RET
VARIABLE T_REFOCUS
VARIABLE T_REFOCUS_2
\ COMMON TR 2 f
\ COMMON TE 4 f
\ COMMON TE_2 6 f
\ COMMON TE_EFF 8 f
\ COMMON REPORT_ON a f
2VARIABLE TACQ
2VARIABLE TACQ_2
2VARIABLE TEMPL1
2VARIABLE TEMPL2
2VARIABLE TEMPL3
2VARIABLE TEMPL4
2VARIABLE TEMPL5
2VARIABLE TR_MIN
2VARIABLE TASS
\ COMMON T_GS_COMP c f
\ COMMON TCRUSH e f
VARIABLE RF_SP_ANGLE
VARIABLE DEG_90
VARIABLE DEG_117
VARIABLE RFSP_ON
2VARIABLE RF_INC
2VARIABLE RF_SP_TEMP
VARIABLE PHASE_ANG
VARIABLE DEG_360
VARIABLE OVERHEAD
VARIABLE REMAINDER_PHASE
VARIABLE PHASE_CORRECTION
VARIABLE PHASE_CORRECTION_0
VARIABLE PHASE_CORRECTION_1
VARIABLE PHASE_CORRECTION_2
\ COMMON RF_ON 10 f
\ COMMON SUBJ_ANGLE_X 12 f
\ COMMON SUBJ_ANGLE_Y 14 f
\ COMMON SUBJ_ANGLE_Z 16 f
\ COMMON RFCAL 18 f
\ COMMON MHZ 1a f
\ COMMON KHZ 1c f
\ COMMON HZ 1e f
\ COMMON RX1MHZ 20 f
\ COMMON REC_FREQ 22 f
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
\ COMMON GATING 24 f
\ COMMON CARDIAC_DEL 26 f
VARIABLE FLOW_COMP_ON
VARIABLE PE_FLOW
VARIABLE PE_FLOW_SEC
VARIABLE GR_FLOW
VARIABLE GS_FLOW
VARIABLE FLOW_MAT
VARIABLE T_FLOW_1
VARIABLE T_FLOW_2
VARIABLE T_FLOW_TEMP
VARIABLE SLICE_LIST_1
VARIABLE SLICE_LIST_2
VARIABLE REF_LIST
\ COMMON MTC_ON 28 f
\ COMMON MTC_DELAY 2a f
\ COMMON MTC_SCALE 2c f
\ COMMON MTC_FREQ 2e f
\ COMMON MTC_TCRUSH 30 f
\ COMMON MTC_GR_AMP 32 f
VARIABLE MTC_DELAY_CAL
VARIABLE TSELMTC
VARIABLE MTC_DELAY_MIN
VARIABLE MTC_RFNUM
VARIABLE MTC_AMP
VARIABLE MTC_MAT
VARIABLE MTC_LIST
\ COMMON P_SAT_SCALE 34 f
\ COMMON SAT_TCRUSH 36 f
\ COMMON SAT_GR_AMP 38 f
VARIABLE RFNUM_SAT
VARIABLE TSEL_SAT
VARIABLE SAT_PULSE_BWDTH
VARIABLE FOV_SAT_SLICE_FREQ
VARIABLE SAT_CRUSH_AMP
VARIABLE SATGS_ON
VARIABLE SAT_LIST
VARIABLE SAT_CHANNEL
VARIABLE GS_SAT
VARIABLE P_SAT_MUL
VARIABLE SAT_MAT
VARIABLE SAT_MAT_2
VARIABLE SAT_ORIENT
VARIABLE SAT_FOV_SCALE
2VARIABLE SAT_SLICE_FREQ_LONG
VARIABLE PE_REPHASE_ON
VARIABLE GRAD_SPOIL_ON
VARIABLE GRAD_SPOIL_AMP
VARIABLE SLICE_REPHASE
\ COMMON GRAD_AMP 3a f
VARIABLE SLICE_LIST
VARIABLE READ_LIST
VARIABLE PHASE_LIST
VARIABLE REFOCUS_LIST
VARIABLE CRUSH_LIST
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
\ COMMON GR_COMP_SCALE 3c f
\ COMMON GS_COMP_SCALE 3e f
\ COMMON GR_ON 40 f
\ COMMON GP_ON 42 f
\ COMMON GS_ON 44 f
VARIABLE PHASE_90
VARIABLE PHASE_180
VARIABLE PHASE_117
VARIABLE TSEL90
VARIABLE TSEL180
\ COMMON P90_MUL 46 f
\ COMMON P180_MUL 48 f
VARIABLE WARMUP 20 WARMUP !
VARIABLE PHASE_RES 225 PHASE_RES !
VARIABLE RFNUM
VARIABLE PHASE_REC
VARIABLE PHASE_REC_CAL1
VARIABLE PHASE_REC_CAL2
32 CREATE-ARRAY RF_LENGTH
32 CREATE-ARRAY RF_BWDTH
32 CREATE-ARRAY RAD
32 CREATE-ARRAY RWT
32 CREATE-ARRAY RBD
\ COMMON P180_SCALE 4a f
\ COMMON ALPHA 4c f
VARIABLE POS_INDEX
128 CREATE-ARRAY FOV_READ_OFF
128 CREATE-ARRAY FOV_PHASE_OFF
128 CREATE-ARRAY FOV_SLICE_OFF
VARIABLE PHASE_VAR
128 CREATE-ARRAY S_ANGLE_VAR
128 CREATE-ARRAY P_ANGLE_VAR
128 CREATE-ARRAY R_ANGLE_VAR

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
\ COMMON USE_PDD 4e f
\ COMMON PDD_TX_MASK 50 f
\ COMMON PDD_RX_MASK 52 f
\ COMMON PTS_MASK 54 f
VARIABLE SPOIL_LIST
\ COMMON SPOIL_AMP 56 f
\ COMMON TSPOIL 58 f
: MAIN STREAMON DECIMAL
NO_AVERAGES @
   
VIEW_BLOCK @
 /
   
VIEW_BLOCK @
 [ 45207 ,code 48662 ,code ] swapdrop
   
NO_AVERAGES @
 !=
IF
 CR
." No. Averages not a multiple of View Block"
                                      XGOTO 0
THEN
VIEW_BLOCK @
   
SLICE_BLOCK @
 /
   
SLICE_BLOCK @
 [ 45207 ,code 48662 ,code ] swapdrop
   
VIEW_BLOCK @
 !=
IF
 CR
." View Block not a multiple of Slice Block"
                                      XGOTO 0
THEN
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
." No. Averages is not a multiple of 2"
                                      XGOTO 0
THEN
THEN
[ 56832 ,code 78 ,code ] 15 far@
   
0 noop
 >
IF
[ 56832 ,code 82 ,code ] 15 far@
USEROUT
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
 [ 56832 ,code 18408 ,code ]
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
 [ 56832 ,code 1332 ,code ]
7 noop
2* RF_LENGTH +
!
 [ 56832 ,code 3000 ,code ]
7 noop
2* RF_BWDTH +
!
 [ 56832 ,code 17072 ,code ]
8 noop
2* RAD +
!
 [ 56832 ,code 40 ,code ]
8 noop
2* RWT +
!
 [ 56832 ,code -240 ,code ]
8 noop
2* RBD +
!
 [ 56832 ,code 2664 ,code ]
8 noop
2* RF_LENGTH +
!
 [ 56832 ,code 1500 ,code ]
8 noop
2* RF_BWDTH +
!
 [ 56832 ,code 15736 ,code ]
9 noop
2* RAD +
!
 [ 56832 ,code 80 ,code ]
9 noop
2* RWT +
!
 [ 56832 ,code -240 ,code ]
9 noop
2* RBD +
!
 [ 56832 ,code 5328 ,code ]
9 noop
2* RF_LENGTH +
!
 [ 56832 ,code 750 ,code ]
9 noop
2* RF_BWDTH +
!
 [ 56832 ,code 19744 ,code ]
10 noop
2* RAD +
!
20 noop
10 noop
2* RWT +
!
 [ 56832 ,code -240 ,code ]
10 noop
2* RBD +
!
 [ 56832 ,code 2000 ,code ]
10 noop
2* RF_LENGTH +
!
 [ 56832 ,code 3000 ,code ]
10 noop
2* RF_BWDTH +
!
 [ 56832 ,code 13736 ,code ]
11 noop
2* RAD +
!
 [ 56832 ,code 40 ,code ]
11 noop
2* RWT +
!
 [ 56832 ,code -240 ,code ]
11 noop
2* RBD +
!
 [ 56832 ,code 4000 ,code ]
11 noop
2* RF_LENGTH +
!
 [ 56832 ,code 1500 ,code ]
11 noop
2* RF_BWDTH +
!
 [ 56832 ,code 11736 ,code ]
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
 [ 56832 ,code 8000 ,code ]
12 noop
2* RF_LENGTH +
!
 [ 56832 ,code 750 ,code ]
12 noop
2* RF_BWDTH +
!
19 noop
FLOW_MAT !
20 noop
PE_FLOW !
 [ 56832 ,code 276 ,code ]
PE_FLOW_SEC !
NO_DISCARD @
DISCARD
1 noop
PHASE_INCREMENT
SAMPLE_PERIOD @
S>D
TACQ 2!
TACQ q2@
   
NO_SAMPLES @
   
NO_DISCARD @
 +
S>D
 D*
   
10 noop
S>D
 D/
TACQ 2!
TACQ q2@
   
SAMPLE_PERIOD @
   
NO_DISCARD @
 [ 45207 ,code 48662 ,code ] swapdrop
S>D
 [ 56832 ,code 10 ,code 56832 ,code 0 ,code  ]
 D/
 D+
   
 [ 56832 ,code 100 ,code ]
   
ASYMM @
 -
S>D
 D*
   
 [ 56832 ,code 100 ,code 56832 ,code 0 ,code  ]
 D/
TASS 2!
SAMPLE_PERIOD @
ACQPAD
   
10 noop
 /
TFILTER !
RFNUM @
2* RF_LENGTH +
@
TSEL90 !
TSEL90 @
TSEL180 !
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
3 noop
   
OVERSAMPLE @
 +
GR_OVERSAMPLE !
3 noop
   
OVERSAMPLE @
 -
GR_UNDERSAMPLE !
3 noop
   
OVERSAMPLE2 @
 +
GP_OVERSAMPLE !
3 noop
   
OVERSAMPLE2 @
 -
GP_UNDERSAMPLE !
0 noop
GS_COMP_S !
0 noop
T_REFOCUS !
 [ 56832 ,code 4000 ,code ]
GR_OVERSAMPLE @
GR_UNDERSAMPLE @
 */
SCALE_READ_OFF !
 [ 56832 ,code 400 ,code ]
SCALE_SLICE_OFF !
 [ 56832 ,code 4000 ,code ]
GP_OVERSAMPLE @
GP_UNDERSAMPLE @
 */
SCALE_PHASE_OFF !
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
GP_INIT_VAR @
S>D
TEMPL1 2!
GP_UNDERSAMPLE @
S>D
TEMPL2 2!
GP_OVERSAMPLE @
S>D
TEMPL3 2!
TEMPL1 q2@
   
TEMPL2 q2@
 D*
   
 [ 56832 ,code 2500 ,code 56832 ,code 0 ,code  ]
 D*
   
TEMPL3 q2@
 D/
TEMPL1 2!
TEMPL1 q2@
   
TREF @
   
TRAMP @
 +
S>D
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
." FOV too small in phase encode direction"
                                      XGOTO 0
THEN
TEMPL1 q2@
DROP
GP_INIT_VAR_RESCALE !
TEMPL1 q2@
DROP
2 noop
NO_VIEWS @
 */
GP_INC !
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
."  Slice thickness too small for pulse selected "
                                      XGOTO 0
THEN
TEMPL1 q2@
DROP
GS_VAR_RESCALE !
TSEL90 @
   
TRAMP @
 +
   
2 noop
 /
S>D
TEMPL1 2!
TREF @
   
TRAMP @
 +
S>D
TEMPL2 2!
GS_VAR_RESCALE @
S>D
TEMPL1 q2@
 D*
   
TEMPL2 q2@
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
."  Slice refocussing lobe too large !"
 CR
."  Select a longer RF pulse "
 CR
                                      XGOTO 0
THEN
TEMPL1 q2@
DROP
GS_COMP !
FLOW_COMP_ON @
IF
TREF @
S>D
TASS q2@
   
2 noop
S>D
 D/
 D+
   
3 noop
   
TRAMP @
 [ 45207 ,code 48662 ,code ] swapdrop
   
2 noop
 /
S>D
 D+
TEMPL1 2!
TSEL90 @
   
2 noop
 /
   
TRAMP @
 +
S>D
TEMPL2 2!
GR_VAR @
S>D
TEMPL3 2!
GR_UNDERSAMPLE @
S>D
TEMPL4 2!
GR_OVERSAMPLE @
S>D
TEMPL5 2!
TEMPL3 q2@
   
TEMPL4 q2@
 D*
   
TEMPL5 q2@
 D/
TEMPL3 2!
TEMPL3 q2@
DROP
GR_FLOW !
 ELSE
TASS q2@
   
2 noop
S>D
 D/
   
TRAMP @
   
2 noop
 /
S>D
 D+
TEMPL1 2!
TREF @
   
TRAMP @
 +
S>D
TEMPL2 2!
GR_VAR @
S>D
TEMPL3 2!
GR_UNDERSAMPLE @
S>D
TEMPL4 2!
GR_OVERSAMPLE @
S>D
TEMPL5 2!
TEMPL3 q2@
   
TEMPL4 q2@
 D*
   
TEMPL5 q2@
 D/
TEMPL3 2!
0 noop
GR_FLOW !
THEN
DACMAXLONG q2@
   
TEMPL3 q2@
 D+
DROP
RET !
RET @
   
0 noop
 <
IF
."  FOV too small for main read pulse "
                                      XGOTO 0
THEN
TEMPL3 q2@
DROP
GR_VAR_S !
TEMPL1 q2@
   
DACMAXLONG q2@
 D>
IF
TEMPL3 q2@
   
TEMPL1 q2@
 D*
   
TEMPL2 q2@
 D/
TEMPL3 2!
 ELSE
TEMPL3 q2@
DROP
TEMPL1 q2@
DROP
TEMPL2 q2@
DROP
 */
S>D
TEMPL3 2!
THEN
DACMAXLONG q2@
   
TEMPL3 q2@
 D+
DROP
RET !
RET @
   
0 noop
 <
IF
."  FOV too small for read preparation pulse "
                                      XGOTO 0
THEN
TEMPL3 q2@
DROP
GR_COMP !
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
[ 56832 ,code 22 ,code ] 15 far@
[ 56832 ,code 20 ,code ] 15 far@
[ 56832 ,code 18 ,code ] 15 far@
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
0 noop
MR3040_SETLISTADDRESS
MR3040_INITLIST
SLICE_LIST_1 !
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
SLICE_REPHASE @
   
0 noop
 =
   
FLOW_COMP_ON @
   
0 noop
 =
 AND
IF
0 noop
26 noop
 [ 56832 ,code 50 ,code ]
1 noop
MR3040_OUTPUT
TREF @
CLOCK @
 [ 56832 ,code 39 ,code ]
MR3040_DELAY
0 noop
 [ 56832 ,code 39 ,code ]
 [ 56832 ,code 50 ,code ]
1 noop
MR3040_OUTPUT
THEN
SLICE_REPHASE @
   
0 noop
 =
   
FLOW_COMP_ON @
   
1 noop
 =
 AND
IF
0 noop
26 noop
 [ 56832 ,code 50 ,code ]
1 noop
MR3040_OUTPUT
2 noop
   
TREF @
 [ 45207 ,code 48662 ,code ] swapdrop
   
TRAMP @
 +
CLOCK @
 [ 56832 ,code 39 ,code ]
MR3040_DELAY
0 noop
 [ 56832 ,code 39 ,code ]
 [ 56832 ,code 50 ,code ]
1 noop
MR3040_OUTPUT
0 noop
 [ 56832 ,code 143 ,code ]
 [ 56832 ,code 50 ,code ]
1 noop
MR3040_OUTPUT
TSEL90 @
   
2 noop
 /
   
TRAMP @
   
2 noop
 /
 -
CLOCK @
 [ 56832 ,code 65 ,code ]
MR3040_DELAY
0 noop
 [ 56832 ,code 65 ,code ]
 [ 56832 ,code 50 ,code ]
1 noop
MR3040_OUTPUT
THEN
MR3040_INITLIST
SLICE_LIST_2 !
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
FLOW_COMP_ON @
IF
0 noop
26 noop
 [ 56832 ,code 50 ,code ]
1 noop
MR3040_OUTPUT
0 noop
MR3040_HOLD
0 noop
 [ 56832 ,code 39 ,code ]
 [ 56832 ,code 50 ,code ]
1 noop
MR3040_OUTPUT
THEN
MR3040_INITLIST
REF_LIST !
FLOW_COMP_ON @
   
0 noop
 =
IF
0 noop
0 noop
 [ 56832 ,code 50 ,code ]
1 noop
MR3040_OUTPUT
TREF @
CLOCK @
13 noop
MR3040_DELAY
0 noop
13 noop
 [ 56832 ,code 50 ,code ]
1 noop
MR3040_OUTPUT
 ELSE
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
0 noop
 [ 56832 ,code 143 ,code ]
 [ 56832 ,code 50 ,code ]
1 noop
MR3040_OUTPUT
TSEL90 @
   
2 noop
 /
CLOCK @
 [ 56832 ,code 65 ,code ]
MR3040_DELAY
0 noop
 [ 56832 ,code 65 ,code ]
 [ 56832 ,code 50 ,code ]
1 noop
MR3040_OUTPUT
THEN
MR3040_INITLIST
READ_LIST !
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
PHASE_LIST !
0 noop
0 noop
 [ 56832 ,code 50 ,code ]
1 noop
MR3040_OUTPUT
TREF @
CLOCK @
13 noop
MR3040_DELAY
0 noop
13 noop
 [ 56832 ,code 50 ,code ]
1 noop
MR3040_OUTPUT
0 noop
PHASE_REC !
SYNC
STARTTIMER
0 noop
IMAGE_AV !
LABEL 1
GP_INIT_VAR_RESCALE @
GP_VAR !
0 noop
CURRENT_VIEW !
LABEL 2
CURRENT_VIEW @
   
1 noop
 +
CURRENT_VIEW !
0 noop
VIEW_AV !
LABEL 3
0 noop
CURRENT_SLICE !
LABEL 4
CURRENT_SLICE @
   
1 noop
 +
CURRENT_SLICE !
0 noop
SLICE_AV !
VIEW_AV @
   
IMAGE_AV @
 +
NO_ACQ !
NO_SLICES @
SLICE_INTERLEAVE @
CURRENT_SLICE @
   
1 noop
 -
ORDERTIMETOPOS
POS_INDEX !
SCALE_READ_OFF @
S>D
 [ 56832 ,code 1000 ,code 56832 ,code 0 ,code  ]
 D/
TEMP_MAC_LONG 2!
TEMP_MAC_LONG q2@
   
SAMPLE_PERIOD @
S>D
 D*
TEMP_MAC_LONG 2!
POS_INDEX @
2* FOV_READ_OFF +
@
S>D
 [ 56832 ,code 10000 ,code 56832 ,code 0 ,code  ]
 D*
READ_FREQ_LONG 2!
READ_FREQ_LONG q2@
   
TEMP_MAC_LONG q2@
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
CURRENT_VIEW @
INTTOLONG
   
FOV_PHASE_DEG @
INTTOLONG
 D*
TEMPL1 2!
 [ 56832 ,code 360 ,code ]
 [ 56832 ,code 1000 ,code ]
PHASE_RES @
 */
PHASE_REC_CAL2 !
TEMPL1 q2@
   
PHASE_REC_CAL2 @
S>D
 D/REM
DROP
PHASE_REC !
[ 56832 ,code 66 ,code ] 15 far@
   
0 noop
 =
IF
0 noop
PHASE_REC !
THEN
LABEL 5
[ 56832 ,code 24 ,code ] 15 far@
[ 56832 ,code 76 ,code ] 15 far@
 [ 56832 ,code 90 ,code ]
 */
[ 56832 ,code 70 ,code ] 15 far!
[ 56832 ,code 24 ,code ] 15 far@
[ 56832 ,code 74 ,code ] 15 far@
 [ 56832 ,code 100 ,code ]
 */
[ 56832 ,code 72 ,code ] 15 far!
[ 56832 ,code 70 ,code ] 15 far@
   
 [ 56832 ,code 2047 ,code ]
 >
IF
 [ 56832 ,code 2047 ,code ]
[ 56832 ,code 70 ,code ] 15 far!
THEN
[ 56832 ,code 72 ,code ] 15 far@
   
 [ 56832 ,code 2047 ,code ]
 >
IF
 [ 56832 ,code 2047 ,code ]
[ 56832 ,code 72 ,code ] 15 far!
THEN
GS_COMP @
S>D
TEMPL4 2!
TEMPL4 q2@
   
GS_COMP @
[ 56832 ,code 62 ,code ] 15 far@
 [ 56832 ,code 1000 ,code ]
 */
S>D
 D+
TEMPL4 2!
TEMPL4 q2@
DROP
GS_COMP_S !
TEMPL4 q2@
   
DACMAXLONG q2@
 D+
   
0 noop
S>D
 D<
IF
." Reduce Slice compensation"
 CR
                                      XGOTO 0
THEN
TSEL90 @
   
TRAMP @
 +
   
2 noop
 /
   
TSEL90 @
   
TRAMP @
 +
[ 56832 ,code 62 ,code ] 15 far@
 [ 56832 ,code 2000 ,code ]
 */
 +
T_REFOCUS !
TSEL90 @
   
TRAMP @
 +
   
[ 56832 ,code 14 ,code ] 15 far@
 +
T_FLOW_TEMP !
2 noop
   
T_FLOW_TEMP @
 [ 45207 ,code 48662 ,code ] swapdrop
   
TSEL180 @
   
2 noop
 /
   
[ 56832 ,code 14 ,code ] 15 far@
 +
   
TSEL90 @
   
2 noop
 /
 +
   
TRAMP @
 +
 -
T_FLOW_1 !
T_FLOW_TEMP @
   
TRAMP @
 -
T_FLOW_2 !
SLICE_REPHASE @
   
0 noop
 =
IF
TSEL180 @
   
2 noop
 /
   
[ 56832 ,code 14 ,code ] 15 far@
 +
   
TRAMP @
   
2 noop
 /
 +
T_FLOW_1 !
TSEL180 @
   
2 noop
 /
   
[ 56832 ,code 14 ,code ] 15 far@
 +
   
TRAMP @
   
2 noop
 /
 -
T_FLOW_2 !
THEN
TSEL90 @
   
2 noop
 /
   
4 noop
   
TRAMP @
 [ 45207 ,code 48662 ,code ] swapdrop
 +
   
TREF @
 +
   
[ 56832 ,code 14 ,code ] 15 far@
 +
   
TSEL180 @
   
2 noop
 /
 +
   
FLOW_COMP_ON @
   
3 noop
   
TRAMP @
 [ 45207 ,code 48662 ,code ] swapdrop
   
TREF @
 +
   
TSEL90 @
   
2 noop
 /
 +
   
TRAMP @
   
2 noop
 /
 -
 [ 45207 ,code 48662 ,code ] swapdrop
 +
S>D
TEMPL1 2!
SLICE_REPHASE @
   
0 noop
 =
IF
TSEL180 @
   
2 noop
 /
   
2 noop
   
TRAMP @
 [ 45207 ,code 48662 ,code ] swapdrop
 +
S>D
TASS q2@
   
2 noop
S>D
 D/
 D+
   
[ 56832 ,code 14 ,code ] 15 far@
S>D
 D+
   
FLOW_COMP_ON @
   
2 noop
   
TRAMP @
 [ 45207 ,code 48662 ,code ] swapdrop
   
T_FLOW_1 @
 +
   
T_FLOW_2 @
 +
 [ 45207 ,code 48662 ,code ] swapdrop
S>D
 D+
TEMPL2 2!
 ELSE
TSEL180 @
   
2 noop
 /
   
2 noop
   
TRAMP @
 [ 45207 ,code 48662 ,code ] swapdrop
 +
S>D
TASS q2@
   
2 noop
S>D
 D/
 D+
   
[ 56832 ,code 14 ,code ] 15 far@
S>D
 D+
   
T_REFOCUS @
S>D
 D+
   
FLOW_COMP_ON @
   
2 noop
   
TRAMP @
 [ 45207 ,code 48662 ,code ] swapdrop
   
T_FLOW_1 @
 +
   
T_FLOW_2 @
 +
 [ 45207 ,code 48662 ,code ] swapdrop
S>D
 D+
TEMPL1 2!
THEN
TEMPL2 q2@
   
TEMPL1 q2@
 D>
IF
TEMPL2 q2@
TEMPL1 2!
THEN
[ 56832 ,code 10 ,code ] 15 far@
   
1 noop
 =
IF
TEMPL1 q2@
   
2 noop
S>D
 D*
   
 [ 56832 ,code 1000 ,code 56832 ,code 0 ,code  ]
 D/
   
TEMPL1 q2@
   
2 noop
S>D
 D*
   
TEMPL1 q2@
   
2 noop
S>D
 D*
   
 [ 56832 ,code 1000 ,code 56832 ,code 0 ,code  ]
 D/
   
 [ 56832 ,code 1000 ,code 56832 ,code 0 ,code  ]
 D*
 D-
   
 [ 56832 ,code 500 ,code 56832 ,code 0 ,code  ]
 D/
 D+
DROP
RET !
."  Min TE = "
RET @
 .
."  ms "
 CR
."  "
THEN
[ 56832 ,code 4 ,code ] 15 far@
S>D
TEMPL3 2!
TEMPL3 q2@
   
 [ 56832 ,code 500 ,code 56832 ,code 0 ,code  ]
 D*
   
TEMPL1 q2@
 D-
TEMPL3 2!
TEMPL3 q2@
   
0 noop
S>D
 D<
   
TEMPL3 q2@
   
 [ 56832 ,code -500 ,code ]
S>D
 D>
 &&
IF
0 noop
S>D
TEMPL3 2!
THEN
TEMPL3 q2@
   
0 noop
S>D
 D<
IF
TEMPL3 q2@
   
2 noop
S>D
 D*
   
 [ 56832 ,code 1000 ,code 56832 ,code 0 ,code  ]
 D/
   
TEMPL3 q2@
   
2 noop
S>D
 D*
   
TEMPL3 q2@
   
2 noop
S>D
 D*
   
 [ 56832 ,code 1000 ,code 56832 ,code 0 ,code  ]
 D/
   
 [ 56832 ,code 1000 ,code 56832 ,code 0 ,code  ]
 D*
 D-
   
 [ 56832 ,code 500 ,code 56832 ,code 0 ,code  ]
 D/
 D+
DROP
RET !
."  TE is too short by "
RET @
 0-
 .
."  ms"
 CR
                                      XGOTO 0
THEN
TSEL90 @
   
2 noop
 /
   
4 noop
   
TRAMP @
 [ 45207 ,code 48662 ,code ] swapdrop
 +
   
TREF @
 +
   
[ 56832 ,code 14 ,code ] 15 far@
 +
   
TSEL180 @
   
2 noop
 /
 +
   
FLOW_COMP_ON @
   
3 noop
   
TRAMP @
 [ 45207 ,code 48662 ,code ] swapdrop
   
TREF @
 +
   
TSEL90 @
   
2 noop
 /
 +
   
TRAMP @
   
2 noop
 /
 -
 [ 45207 ,code 48662 ,code ] swapdrop
 +
S>D
TEMPL1 2!
[ 56832 ,code 4 ,code ] 15 far@
S>D
TEMPL3 2!
TEMPL3 q2@
   
 [ 56832 ,code 500 ,code 56832 ,code 0 ,code  ]
 D*
   
TEMPL1 q2@
 D-
TEMPL3 2!
TEMPL3 q2@
   
2 noop
S>D
 D/
TEMPL3 2!
TEMPL3 q2@
   
 [ 56832 ,code 1000 ,code ]
S>D
 D/
DROP
TE_MS !
 [ 56832 ,code 1000 ,code ]
   
TE_MS @
 [ 45207 ,code 48662 ,code ] swapdrop
S>D
TEMPL1 2!
TEMPL3 q2@
   
TEMPL1 q2@
 D-
DROP
TE_US !
SLICE_REPHASE @
   
0 noop
 =
IF
TSEL180 @
   
2 noop
 /
   
2 noop
   
TRAMP @
 [ 45207 ,code 48662 ,code ] swapdrop
 +
S>D
TASS q2@
   
2 noop
S>D
 D/
 D+
   
[ 56832 ,code 14 ,code ] 15 far@
S>D
 D+
   
FLOW_COMP_ON @
   
2 noop
   
TRAMP @
 [ 45207 ,code 48662 ,code ] swapdrop
   
T_FLOW_1 @
 +
   
T_FLOW_2 @
 +
 [ 45207 ,code 48662 ,code ] swapdrop
S>D
 D+
TEMPL1 2!
 ELSE
TSEL180 @
   
2 noop
 /
   
2 noop
   
TRAMP @
 [ 45207 ,code 48662 ,code ] swapdrop
 +
S>D
TASS q2@
   
2 noop
S>D
 D/
 D+
   
[ 56832 ,code 14 ,code ] 15 far@
S>D
 D+
   
T_REFOCUS @
S>D
 D+
   
FLOW_COMP_ON @
   
2 noop
   
TRAMP @
 [ 45207 ,code 48662 ,code ] swapdrop
   
T_FLOW_1 @
 +
   
T_FLOW_2 @
 +
 [ 45207 ,code 48662 ,code ] swapdrop
S>D
 D+
TEMPL1 2!
THEN
[ 56832 ,code 4 ,code ] 15 far@
S>D
TEMPL3 2!
TEMPL3 q2@
   
 [ 56832 ,code 500 ,code 56832 ,code 0 ,code  ]
 D*
   
TEMPL1 q2@
 D-
TEMPL3 2!
TEMPL3 q2@
   
 [ 56832 ,code 1000 ,code ]
S>D
 D/
DROP
TE_MS_2 !
 [ 56832 ,code 1000 ,code ]
   
TE_MS_2 @
 [ 45207 ,code 48662 ,code ] swapdrop
S>D
TEMPL1 2!
TEMPL3 q2@
   
TEMPL1 q2@
 D-
DROP
TE_US_2 !
[ 56832 ,code 4 ,code ] 15 far@
S>D
 [ 56832 ,code 1000 ,code 56832 ,code 0 ,code  ]
 D*
   
TACQ q2@
 D+
   
TASS q2@
   
2 noop
S>D
 D/
 D-
   
TFILTER @
S>D
 D+
   
2 noop
   
TRAMP @
 [ 45207 ,code 48662 ,code ] swapdrop
S>D
 D+
   
TSEL90 @
   
2 noop
 /
S>D
 D+
   
2 noop
   
TRAMP @
 [ 45207 ,code 48662 ,code ] swapdrop
S>D
 D+
   
[ 56832 ,code 88 ,code ] 15 far@
S>D
 D+
   
 [ 56832 ,code 5000 ,code 56832 ,code 0 ,code  ]
 D+
TR_MIN 2!
[ 56832 ,code 2 ,code ] 15 far@
S>D
 [ 56832 ,code 1000 ,code 56832 ,code 0 ,code  ]
 D*
   
NO_SLICES @
S>D
 D/
   
TR_MIN q2@
 D-
   
 [ 56832 ,code 1000 ,code 56832 ,code 0 ,code  ]
 D/
DROP
TR_EXTEND !
TR_EXTEND @
   
0 noop
 <
IF
."  TR too short extend by "
TR_MIN q2@
   
[ 56832 ,code 2 ,code ] 15 far@
S>D
 [ 56832 ,code 1000 ,code 56832 ,code 0 ,code  ]
 D*
   
NO_SLICES @
S>D
 D/
 D-
   
NO_SLICES @
S>D
 D*
   
 [ 56832 ,code 1000 ,code 56832 ,code 0 ,code  ]
 D/
   
1 noop
S>D
 D+
DROP
 .
."  ms"
 CR
."  "
NO_SLICES @
   
1 noop
 >
IF
." or decrease number of slices "
 CR
THEN
                                      XGOTO 0
THEN
[ 56832 ,code 10 ,code ] 15 far@
   
1 noop
 =
IF
."  Min TR = "
TR_MIN q2@
   
NO_SLICES @
S>D
 D*
   
 [ 56832 ,code 1000 ,code 56832 ,code 0 ,code  ]
 D/
   
1 noop
S>D
 D+
DROP
 .
."  ms "
 CR
THEN
 [ 56832 ,code 255 ,code ]
MR3040_SELECTMATRIX
GR_COMP @
   
[ 56832 ,code 60 ,code ] 15 far@
 +
S>D
TEMPL3 2!
TEMPL3 q2@
DROP
GR_COMP_S !
TEMPL3 q2@
   
DACMAXLONG q2@
 D+
   
0 noop
S>D
 D<
IF
." Reduce Read compensation"
 CR
                                      XGOTO 0
THEN
 [ 56832 ,code 24000 ,code ]
WAITTIMER
STARTTIMER
1 noop
[ 56832 ,code 68 ,code ] 15 far@
   
GS_VAR_RESCALE @
 [ 45207 ,code 48662 ,code ] swapdrop
0 noop
0 noop
CREATEMATRIXTEST
IF
                                      XGOTO 0
THEN
[ 56832 ,code 99 ,code ] us
3 noop
0 noop
0 noop
[ 56832 ,code 64 ,code ] 15 far@
   
GR_VAR_S @
 [ 45207 ,code 48662 ,code ] swapdrop
CREATEMATRIXTEST
IF
                                      XGOTO 0
THEN
[ 56832 ,code 99 ,code ] us
2 noop
[ 56832 ,code 68 ,code ] 15 far@
   
GS_COMP_S @
 [ 45207 ,code 48662 ,code ] swapdrop
[ 56832 ,code 66 ,code ] 15 far@
   
GP_VAR @
 [ 45207 ,code 48662 ,code ] swapdrop
[ 56832 ,code 64 ,code ] 15 far@
   
GR_COMP_S @
 [ 45207 ,code 48662 ,code ] swapdrop
CREATEMATRIXTEST
IF
                                      XGOTO 0
THEN
[ 56832 ,code 99 ,code ] us
 [ 56832 ,code 258 ,code ]
[ 56832 ,code 68 ,code ] 15 far@
   
GS_VAR_RESCALE @
 [ 45207 ,code 48662 ,code ] swapdrop
0 noop
[ 56832 ,code 64 ,code ] 15 far@
   
GR_FLOW @
 [ 45207 ,code 48662 ,code ] swapdrop
CREATEMATRIXTEST
IF
                                      XGOTO 0
THEN
[ 56832 ,code 99 ,code ] us
PE_FLOW @
[ 56832 ,code 68 ,code ] 15 far@
   
GS_COMP_S @
 [ 45207 ,code 48662 ,code ] swapdrop
[ 56832 ,code 66 ,code ] 15 far@
   
GP_VAR @
 [ 45207 ,code 48662 ,code ] swapdrop
0 noop
CREATEMATRIXTEST
IF
                                      XGOTO 0
THEN
[ 56832 ,code 99 ,code ] us
PE_FLOW_SEC @
[ 56832 ,code 68 ,code ] 15 far@
   
GS_VAR_RESCALE @
 [ 45207 ,code 48662 ,code ] swapdrop
0 noop
[ 56832 ,code 64 ,code ] 15 far@
   
GR_COMP_S @
 [ 45207 ,code 48662 ,code ] swapdrop
CREATEMATRIXTEST
IF
                                      XGOTO 0
THEN
[ 56832 ,code 99 ,code ] us
 [ 56832 ,code 254 ,code ]
[ 56832 ,code 68 ,code ] 15 far@
   
[ 56832 ,code 86 ,code ] 15 far@
 [ 45207 ,code 48662 ,code ] swapdrop
0 noop
0 noop
CREATEMATRIXTEST
IF
                                      XGOTO 0
THEN
[ 56832 ,code 99 ,code ] us
FOV_READ_FREQ @
   
[ 56832 ,code 34 ,code ] 15 far@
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
[ 56832 ,code 26 ,code ] 15 far@
[ 56832 ,code 28 ,code ] 15 far@
   
KHZ_NEW2 @
 +
[ 56832 ,code 30 ,code ] 15 far@
   
HZ_NEW2 @
 +
[ 56832 ,code 32 ,code ] 15 far@
FREQUENCY
FOV_READ_FREQ @
   
[ 56832 ,code 34 ,code ] 15 far@
 +
OFFSET_FREQUENCY
0 noop
FREQUENCY_BUFFER
[ 56832 ,code 26 ,code ] 15 far@
[ 56832 ,code 28 ,code ] 15 far@
   
KHZ_NEW @
 +
[ 56832 ,code 30 ,code ] 15 far@
   
HZ_NEW @
 +
[ 56832 ,code 32 ,code ] 15 far@
FREQUENCY
FOV_SLICE_FREQ @
OFFSET_FREQUENCY
RESET_FREQUENCY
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
PHASE_REC @
RET !
RFSP_ON @
   
0 noop
 >
IF
RF_INC q2@
   
 [ 56832 ,code 1 ,code 56832 ,code 0 ,code  ]
 D+
RF_INC 2!
RF_INC q2@
   
 [ 56832 ,code -23416 ,code 56832 ,code 0 ,code  ]
 D/REM
RF_SP_TEMP 2!
RF_SP_TEMP q2@
   
DEG_117 @
S>D
 D*
RF_SP_TEMP 2!
RF_SP_TEMP q2@
   
DEG_90 @
   
4 noop
 [ 45207 ,code 48662 ,code ] swapdrop
S>D
 D/REM
RF_SP_TEMP 2!
RF_SP_ANGLE @
S>D
RF_SP_TEMP q2@
 D+
DROP
RF_SP_ANGLE !
RF_SP_ANGLE @
   
DEG_90 @
   
4 noop
 [ 45207 ,code 48662 ,code ] swapdrop
 n/rem
RF_SP_ANGLE !
PHASE_90 @
   
RF_SP_ANGLE @
 +
TEMP_MAC !
TEMP_MAC @
   
DEG_90 @
   
4 noop
 [ 45207 ,code 48662 ,code ] swapdrop
 n/rem
TEMP_MAC !
TEMP_MAC @
PHASE_90 !
PHASE_180 @
   
RF_SP_ANGLE @
 +
TEMP_MAC !
TEMP_MAC @
   
DEG_90 @
   
4 noop
 [ 45207 ,code 48662 ,code ] swapdrop
 n/rem
TEMP_MAC !
TEMP_MAC @
PHASE_180 !
RET @
   
RF_SP_ANGLE @
 +
TEMP_MAC !
TEMP_MAC @
   
DEG_90 @
   
4 noop
 [ 45207 ,code 48662 ,code ] swapdrop
 n/rem
TEMP_MAC !
TEMP_MAC @
RET !
THEN
0 noop
[ 56832 ,code 16 ,code ] 15 far!
[ 56832 ,code 0 ,code ] 15 far@
   
0 noop
 >
IF
4 noop
[ 56832 ,code 16 ,code ] 15 far!
THEN
RET @
RPHASE
PHASE_90 @
PHASE
 [ 56832 ,code 24000 ,code ]
WAITTIMER
HOSTREQUEST
TIME !
[ 56832 ,code 84 ,code ] 15 far@
SYSTEMOUT
RESYNC
[ 56832 ,code 36 ,code ] 15 far@
IF
19 noop
dup6g! 24 g!
BEGIN
NOOP
 [ 56832 ,code 32 ,code ]
1bg@drop 24G@SWAPAND
   
0 noop
 !=
 UNTIL
[ 56832 ,code 38 ,code ] 15 far@
   
2 noop
 >
IF
[ 56832 ,code 38 ,code ] 15 far@
ms
THEN
THEN
STARTTIMER
REF_LIST @
2 noop
MR3040_SETLIST
PHASE_LIST @
 [ 56832 ,code 32 ,code ]
MR3040_SETLIST
SLICE_LIST_1 @
 [ 56832 ,code 512 ,code ]
MR3040_SETLIST
1 noop
MR3040_SELECTMATRIX
[ 56832 ,code 78 ,code ] 15 far@
   
0 noop
 >
IF
[ 56832 ,code 80 ,code ] 15 far@
USEROUT
THEN
 [ 56832 ,code 1000 ,code ]
WAITTIMER
CLOCK @
MR3040_CLOCK
 [ 56832 ,code 512 ,code ]
MR3040_START
TRAMP @
   
22 noop
   
WARMUP @
 +
 -
TEMP_MAC !
TEMP_MAC @
 2- us 0.7us
[ 56832 ,code 70 ,code ] 15 far@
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
0 noop
RFAMPON
WARMUP @
 2- us 0.7us
[ 56832 ,code 16 ,code ] 15 far@
RFON
MR3031_GO
TSEL90 @
   
3 noop
 -
TEMP_MAC !
TEMP_MAC @
 2- us 0.7us
0 noop
RFON
STARTTIMER
 [ 56832 ,code 512 ,code ]
MR3040_CONTINUE
TRAMP @
   
10 noop
 [ 45207 ,code 48662 ,code ] swapdrop
RET !
RET @
WAITTIMER
2 noop
MR3040_SELECTMATRIX
TE_MS @
   
0 noop
 >
IF
TE_MS @
0.8us ms
THEN
TE_US @
   
4 noop
 >
IF
TE_US @
 2- us 0.7us
THEN
STARTTIMER
FLOW_COMP_ON @
   
1 noop
 =
IF
2 noop
MR3040_START
TRAMP @
   
10 noop
 [ 45207 ,code 48662 ,code ] swapdrop
RET !
TSEL90 @
   
2 noop
 /
   
TRAMP @
   
2 noop
 /
 +
DEL1 !
RET @
WAITTIMER
TREF @
 2- us 0.7us
2 noop
MR3040_CONTINUE
TRAMP @
 2- us 0.7us
PE_FLOW @
MR3040_SELECTMATRIX
DEL1 @
 2- us 0.7us
 [ 56832 ,code 32 ,code ]
MR3040_START
TRAMP @
 2- us 0.7us
TREF @
 2- us 0.7us
STARTTIMER
 ELSE
 [ 56832 ,code 34 ,code ]
MR3040_START
TRAMP @
   
10 noop
 [ 45207 ,code 48662 ,code ] swapdrop
RET !
RET @
WAITTIMER
TREF @
 2- us 0.7us
STARTTIMER
THEN
TRAMP @
   
10 noop
 [ 45207 ,code 48662 ,code ] swapdrop
RET !
PHASE_180 @
PHASE
RET @
WAITTIMER
TE_MS @
   
0 noop
 >
IF
TE_MS @
0.8us ms
THEN
TE_US @
   
4 noop
 >
IF
TE_US @
 2- us 0.7us
THEN
1 noop
MR3040_SELECTMATRIX
SLICE_LIST_2 @
 [ 56832 ,code 512 ,code ]
MR3040_SETLIST
READ_LIST @
2 noop
MR3040_SETLIST
 [ 56832 ,code 512 ,code ]
MR3040_START
TRAMP @
   
[ 56832 ,code 14 ,code ] 15 far@
 +
   
22 noop
   
WARMUP @
 +
 -
TEMP_MAC !
TEMP_MAC @
 2- us 0.7us
[ 56832 ,code 72 ,code ] 15 far@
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
0 noop
RFAMPON
WARMUP @
 2- us 0.7us
[ 56832 ,code 16 ,code ] 15 far@
RFON
MR3031_GO
TSEL180 @
   
3 noop
 -
TEMP_MAC !
TEMP_MAC @
 2- us 0.7us
0 noop
RFON
SLICE_REPHASE @
IF
T_REFOCUS @
 2- us 0.7us
THEN
[ 56832 ,code 14 ,code ] 15 far@
3- us 0.9us
FLOW_COMP_ON @
IF
T_FLOW_1 @
 2- us 0.7us
 [ 56832 ,code 512 ,code ]
MR3040_CONTINUE
TRAMP @
 2- us 0.7us
TRAMP @
 2- us 0.7us
T_FLOW_2 @
 2- us 0.7us
THEN
 [ 56832 ,code 512 ,code ]
MR3040_CONTINUE
TRAMP @
 2- us 0.7us
TE_MS_2 @
   
0 noop
 >
IF
TE_MS_2 @
0.8us ms
THEN
TE_US_2 @
   
4 noop
 >
IF
TE_US_2 @
 2- us 0.7us
THEN
STARTTIMER
TRAMP @
   
10 noop
 [ 45207 ,code 48662 ,code ] swapdrop
RET !
3 noop
MR3040_SELECTMATRIX
2 noop
MR3040_START
1 noop
FREQUENCY_BUFFER
RESET_FREQUENCY
RET @
WAITTIMER
[ 56832 ,code 59 ,code ] us
[ 56832 ,code 78 ,code ] 15 far@
   
0 noop
 >
IF
[ 56832 ,code 82 ,code ] 15 far@
USEROUT
THEN
SAMPLE_PERIOD @
NO_SAMPLES @
ACQUIRE
[ 56832 ,code 78 ,code ] 15 far@
   
0 noop
 >
IF
[ 56832 ,code 80 ,code ] 15 far@
USEROUT
THEN
2 noop
MR3040_CONTINUE
TRAMP @
 2- us 0.7us
 [ 56832 ,code 254 ,code ]
MR3040_SELECTMATRIX
SPOIL_LIST @
 [ 56832 ,code 512 ,code ]
MR3040_SETLIST
 [ 56832 ,code 512 ,code ]
MR3040_START
TRAMP @
 2- us 0.7us
[ 56832 ,code 88 ,code ] 15 far@
3- us 0.9us
 [ 56832 ,code 512 ,code ]
MR3040_CONTINUE
TRAMP @
 2- us 0.7us
SLICE_LIST_1 @
 [ 56832 ,code 512 ,code ]
MR3040_SETLIST
1 noop
MR3040_SELECTMATRIX
[ 56832 ,code 36 ,code ] 15 far@
   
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
[ 56832 ,code 2 ,code ] 15 far@
   
NO_SLICES @
 /
S>D
TR_MIN q2@
   
 [ 56832 ,code 1000 ,code 56832 ,code 0 ,code  ]
 D/
 D-
   
TIME @
S>D
 D-
DROP
TR_EXTEND !
TR_EXTEND @
   
0 noop
 >
IF
TR_EXTEND @
0.8us ms
THEN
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
XGOTO 5
THEN
CURRENT_SLICE @
   
NO_SLICES @
 <
IF
XGOTO 4
THEN
VIEW_AV @
   
SLICE_BLOCK @
 +
VIEW_AV !
VIEW_AV @
   
VIEW_BLOCK @
 <
IF
XGOTO 3
THEN
GP_VAR @
   
GP_INC @
 -
GP_VAR !
CURRENT_VIEW @
   
NO_VIEWS @
 <
IF
XGOTO 2
THEN
NOOP
IMAGE_AV @
   
VIEW_BLOCK @
 +
IMAGE_AV !
IMAGE_AV @
   
NO_AVERAGES @
 <
IF
XGOTO 1
THEN
LABEL 0
 ;
