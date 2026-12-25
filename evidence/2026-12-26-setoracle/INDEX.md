# Claim index — SetOracle

Pinned upstream commit `0085a1ff885d6a446369cf73a4430f75af22be55`. One row per harness case in `harness/model.py`, in harness order. The harness is synthetic and does not execute postfiatd.

| Claim | Citation; harness case | Expected | Status |
|---|---|---|---|
| C1 | `include/xrpl/protocol/detail/transactions.macro:669-674`; `format_required_fields_present` | format ok | verified |
| C2 | `include/xrpl/protocol/detail/transactions.macro:669-674; src/libxrpl/protocol/STTx.cpp:88-93`; `format_missing_required_rejected` | format_rejected (modelling label, no TER) | verified |
| C3 | `include/xrpl/protocol/detail/transactions.macro:666; src/xrpld/app/tx/detail/Transactor.h:416-420`; `gate_price_oracle_off_tem_disabled` | temDISABLED | verified |
| C4 | `src/xrpld/app/tx/detail/Transactor.h:416-425`; `gate_off_precedes_invalid_flag` | temDISABLED, flag not reached | verified |
| C5 | `src/xrpld/app/tx/detail/SetOracle.h:45-52; src/xrpld/app/tx/detail/Transactor.cpp:302-306`; `flags_zero_pass_base_mask` | tesSUCCESS | verified |
| C6 | `include/xrpl/protocol/TxFlags.h:60-63`; `flags_canonical_sig_pass` | tesSUCCESS | verified |
| C7 | `src/xrpld/app/tx/detail/Transactor.cpp:234-235`; `flags_inner_batch_without_batch_feature_invalid` | temINVALID_FLAG | verified |
| C8 | `include/xrpl/protocol/TxFlags.h:60-63; src/xrpld/app/tx/detail/Transactor.cpp:87-93`; `flags_low_bit_invalid` | temINVALID_FLAG | verified |
| C9 | `src/xrpld/app/tx/detail/SetOracle.cpp:42-44`; `preflight_empty_series_tem_array_empty` | temARRAY_EMPTY | verified |
| C10 | `src/xrpld/app/tx/detail/SetOracle.cpp:45-46; include/xrpl/protocol/Protocol.h:298`; `preflight_eleven_series_tem_array_too_large` | temARRAY_TOO_LARGE | verified |
| C11 | `src/xrpld/app/tx/detail/SetOracle.cpp:42-58; include/xrpl/protocol/Protocol.h:298`; `preflight_ten_series_passes` | tesSUCCESS | verified |
| C12 | `src/xrpld/app/tx/detail/SetOracle.cpp:48-56; include/xrpl/protocol/Protocol.h:295`; `preflight_provider_empty_tem_malformed` | temMALFORMED | verified |
| C13 | `src/xrpld/app/tx/detail/SetOracle.cpp:53-58; include/xrpl/protocol/Protocol.h:295`; `preflight_provider_256_passes` | tesSUCCESS | verified |
| C14 | `src/xrpld/app/tx/detail/SetOracle.cpp:53-56; include/xrpl/protocol/Protocol.h:295`; `preflight_provider_257_tem_malformed` | temMALFORMED | verified |
| C15 | `src/xrpld/app/tx/detail/SetOracle.cpp:53-56; include/xrpl/protocol/Protocol.h:292`; `preflight_uri_257_tem_malformed` | temMALFORMED | verified |
| C16 | `src/xrpld/app/tx/detail/SetOracle.cpp:53-56; include/xrpl/protocol/Protocol.h:301`; `preflight_asset_class_17_tem_malformed` | temMALFORMED | verified |
| C17 | `src/xrpld/app/tx/detail/SetOracle.cpp:48-58; include/xrpl/protocol/Protocol.h:301`; `preflight_asset_class_16_and_absent_optional_pass` | tesSUCCESS | verified |
| C18 | `src/xrpld/app/tx/detail/SetOracle.cpp:42-56`; `preflight_empty_series_precedes_bad_provider` | temARRAY_EMPTY / temARRAY_TOO_LARGE before length check | verified |
| C19 | `src/xrpld/app/tx/detail/SetOracle.cpp:64-67`; `preclaim_no_account_ter_no_account` | terNO_ACCOUNT | verified |
| C20 | `src/xrpld/app/tx/detail/SetOracle.cpp:64-77`; `preclaim_no_account_precedes_bad_time` | terNO_ACCOUNT (no_account branch) | verified |
| C21 | `src/xrpld/app/tx/detail/SetOracle.cpp:75-77; include/xrpl/basics/chrono.h:55-59`; `preclaim_last_update_below_epoch_offset_invalid` | tecINVALID_UPDATE_TIME | verified |
| C22 | `src/xrpld/app/tx/detail/SetOracle.cpp:82-84; include/xrpl/protocol/Protocol.h:306`; `preclaim_time_at_lower_window_edge_passes` | tesSUCCESS (edge inclusive) | verified |
| C23 | `src/xrpld/app/tx/detail/SetOracle.cpp:82-84`; `preclaim_time_below_lower_edge_invalid` | tecINVALID_UPDATE_TIME | verified |
| C24 | `src/xrpld/app/tx/detail/SetOracle.cpp:82-84; include/xrpl/protocol/Protocol.h:306`; `preclaim_time_at_upper_window_edge_passes` | tesSUCCESS (edge inclusive) | verified |
| C25 | `src/xrpld/app/tx/detail/SetOracle.cpp:82-84`; `preclaim_time_above_upper_edge_invalid` | tecINVALID_UPDATE_TIME | verified |
| C26 | `src/xrpld/app/tx/detail/SetOracle.cpp:80-81`; `preclaim_close_time_below_delta_tec_internal` | tecINTERNAL | verified |
| C27 | `src/xrpld/app/tx/detail/SetOracle.cpp:94-97`; `preclaim_base_equals_quote_tem_malformed` | temMALFORMED | verified |
| C28 | `src/xrpld/app/tx/detail/SetOracle.cpp:31-37,98-100`; `preclaim_duplicate_pair_tem_malformed` | temMALFORMED; reversed pair passes | verified |
| C29 | `src/xrpld/app/tx/detail/SetOracle.cpp:98-108`; `preclaim_duplicate_across_add_delete_tem_malformed` | temMALFORMED | verified |
| C30 | `src/xrpld/app/tx/detail/SetOracle.cpp:101-102; include/xrpl/protocol/Protocol.h:310`; `preclaim_scale_21_tem_malformed` | temMALFORMED | verified |
| C31 | `src/xrpld/app/tx/detail/SetOracle.cpp:101-102; src/libxrpl/protocol/InnerObjectFormats.cpp:142-150`; `preclaim_scale_20_and_absent_pass` | tesSUCCESS | verified |
| C32 | `src/xrpld/app/tx/detail/SetOracle.cpp:103-108`; `preclaim_delete_entry_on_create_tem_malformed` | temMALFORMED | verified |
| C33 | `src/xrpld/app/tx/detail/SetOracle.cpp:155-157`; `preclaim_create_missing_provider_tem_malformed` | temMALFORMED | verified |
| C34 | `src/xrpld/app/tx/detail/SetOracle.cpp:155-157`; `preclaim_create_missing_asset_class_tem_malformed` | temMALFORMED | verified |
| C35 | `src/xrpld/app/tx/detail/SetOracle.cpp:158`; `preclaim_create_five_pairs_reserve_one` | adjustReserve 1 | verified |
| C36 | `src/xrpld/app/tx/detail/SetOracle.cpp:158`; `preclaim_create_six_pairs_reserve_two` | adjustReserve 2 | verified |
| C37 | `src/xrpld/app/tx/detail/SetOracle.cpp:166-171; include/xrpl/protocol/Fees.h:48-53`; `preclaim_insufficient_reserve` | tecINSUFFICIENT_RESERVE | verified |
| C38 | `src/xrpld/app/tx/detail/SetOracle.cpp:170-173`; `preclaim_balance_equal_reserve_passes` | tesSUCCESS (strict less-than) | verified |
| C39 | `src/xrpld/app/tx/detail/SetOracle.cpp:125-127`; `preclaim_update_equal_or_older_time_invalid` | tecINVALID_UPDATE_TIME; strictly newer passes | verified |
| C40 | `src/xrpld/app/tx/detail/SetOracle.cpp:114-117,129-130`; `preclaim_update_provider_inconsistent_tem_malformed` | temMALFORMED | verified |
| C41 | `src/xrpld/app/tx/detail/SetOracle.cpp:114-117,129-130`; `preclaim_update_asset_class_inconsistent_tem_malformed` | temMALFORMED | verified |
| C42 | `src/xrpld/app/tx/detail/SetOracle.cpp:114-117,129-130`; `preclaim_update_absent_fields_consistent_pass` | tesSUCCESS | verified |
| C43 | `src/xrpld/app/tx/detail/SetOracle.cpp:132-144`; `preclaim_update_delete_unknown_pair_not_found` | tecTOKEN_PAIR_NOT_FOUND | verified |
| C44 | `src/xrpld/app/tx/detail/SetOracle.cpp:132-144,161-162`; `preclaim_update_delete_all_tec_array_empty` | tecARRAY_EMPTY | verified |
| C45 | `src/xrpld/app/tx/detail/SetOracle.cpp:132-142,163-164`; `preclaim_update_merged_over_ten_tec_array_too_large` | tecARRAY_TOO_LARGE | verified |
| C46 | `src/xrpld/app/tx/detail/SetOracle.cpp:119,146-149,166-167`; `preclaim_update_shrink_adjust_wraps_uint32` | adjustReserve 4294967295, reserve basis ownerCount-1 | verified |
| C47 | `src/xrpld/app/tx/detail/SetOracle.cpp:146-149`; `preclaim_update_grow_and_same_band_adjust` | adjust +1 grow, 0 same band | verified |
| C48 | `src/xrpld/app/tx/detail/SetOracle.cpp:282-326`; `apply_create_success_effects` | tesSUCCESS, insert last | verified |
| C49 | `src/xrpld/app/tx/detail/SetOracle.cpp:315-318`; `apply_create_dir_full_tec_dir_full` | tecDIR_FULL, no insert | verified |
| C50 | `src/xrpld/app/tx/detail/SetOracle.cpp:176-187,322-326`; `apply_create_adjust_fail_tef_internal` | tefINTERNAL, no insert | verified |
| C51 | `src/xrpld/app/tx/detail/SetOracle.cpp:322-324`; `apply_create_six_pairs_owner_count_plus_two` | owner count +2 (6 pairs), +1 (5 pairs) | verified |
| C52 | `src/xrpld/app/tx/detail/SetOracle.cpp:297-309; include/xrpl/protocol/detail/features.macro:42`; `apply_create_sorted_when_fix_price_oracle_order` | series sorted by pair | verified |
| C53 | `src/xrpld/app/tx/detail/SetOracle.cpp:293-296`; `apply_create_tx_order_without_fix` | series in transaction order | verified |
| C54 | `src/xrpld/app/tx/detail/SetOracle.cpp:284-287; include/xrpl/protocol/detail/features.macro:38`; `apply_create_doc_id_only_with_fix_include_keylet` | document ID set only with fix | verified |
| C55 | `src/xrpld/app/tx/detail/SetOracle.cpp:216-231,258-261`; `apply_update_retained_pair_loses_price_and_scale` | retained pair has neither price nor scale | verified |
| C56 | `src/xrpld/app/tx/detail/SetOracle.cpp:234-257`; `apply_update_price_scale_and_delete` | price/scale updated, pair deleted, pair added | verified |
| C57 | `src/xrpld/app/tx/detail/SetOracle.cpp:262-269`; `apply_update_uri_time_and_doc_id_backfill` | URI conditional, time set, backfill gated | verified |
| C58 | `src/xrpld/app/tx/detail/SetOracle.cpp:271-276`; `apply_update_shrink_minus_one_and_adjust_fail` | owner count -1; tefINTERNAL on adjust failure | verified |
| C59 | `src/xrpld/app/tx/detail/Transactor.h:416-428; src/xrpld/app/tx/detail/SetOracle.cpp:42-44`; `flow_gate_off_and_preflight_empty_no_effects` | temDISABLED / temARRAY_EMPTY, no effects | verified |
| C60 | `src/xrpld/app/tx/detail/SetOracle.cpp:198-329`; `never_deletes_oracle_or_transfers` | no entry deletion or transfer effect | verified |
