# Console-order correction, revision 2

Use this revision instead of the previous console_fixed download. Each PPR has its own dated matching folder/file.

The earlier correction sorted scalar records but left array blocks in their old positions. That caused stock E8 to encounter VAR_ARRAY at line158 while the scanner expected b_input_mode. The complete main block now follows the actual PPL PARAMLIST, including all scalar and array placements, and ends before DSP_ROUTINE.

Stock E8 now has b_input_mode, sm_delta, big_delta and no_diff_acq at lines158-161; acq_b starts at162. Diffusion arrays are ordered acq_b, acq_grad, acq_deltas, acq_small_deltas, acq_x, acq_y, acq_z. All100 files were rebuilt and checked for combined order and unchanged parameter dictionaries. PPL/RF implementation and acquisition settings were not changed. Latin-1/CRLF preserved. Vendor simulator acceptance remains unverified here.

Older model reports are explicitly named previous_layout_model_validation.json. They are not checks of these new bytes. Use the original scanning plan and time ledger; run_order.csv maps original IDs to these folders.
