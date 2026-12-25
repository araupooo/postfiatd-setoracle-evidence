#!/usr/bin/env python3
"""Synthetic branch model of SetOracle (OracleSet) at a pinned commit.

This harness is synthetic: it does NOT execute postfiatd, does not build or
link any upstream code, and observes no ledger. It mirrors, in pure Python
(standard library only), the branch order read from the pinned source:
feature gate and base flag mask in generic preflight, the transactor's own
preflight, generic preclaim checks, the transactor's preclaim (account,
update-time window, price-data entry loop, create/update merge, reserve),
and doApply create/update effects. Result strings are the TER names used by
that source; one label ("format_rejected") is a modelling label for a path
where the source produces no TER at all, and is marked as such in the
report.
"""

import hashlib
import json
import sys

PIN = "0085a1ff885d6a446369cf73a4430f75af22be55"

TF_FULLY_CANONICAL_SIG = 0x80000000
TF_INNER_BATCH_TXN = 0x40000000
TF_UNIVERSAL = TF_FULLY_CANONICAL_SIG | TF_INNER_BATCH_TXN
# No getFlagsMask override: base returns tfUniversalMask = ~tfUniversal.
UNIVERSAL_MASK = (~TF_UNIVERSAL) & 0xFFFFFFFF

MAX_SERIES = 10
MAX_PROVIDER = 256
MAX_URI = 256
MAX_ASSET_CLASS = 16
MAX_SCALE = 20
MAX_TIME_DELTA = 300
EPOCH_OFFSET = 946684800

# (field, style) in macro order.
TX_FIELDS = (
    ("sfOracleDocumentID", "soeREQUIRED"),
    ("sfProvider", "soeOPTIONAL"),
    ("sfURI", "soeOPTIONAL"),
    ("sfAssetClass", "soeOPTIONAL"),
    ("sfLastUpdateTime", "soeREQUIRED"),
    ("sfPriceDataSeries", "soeREQUIRED"),
)

# Model clock: close_time is seconds since the Ripple epoch in the source
# arithmetic; a valid sfLastUpdateTime is close_time + EPOCH_OFFSET.
CLOSE = 800_000_000
VALID_TIME = CLOSE + EPOCH_OFFSET


def entry(base, quote, price=100, scale=1):
    """One PriceData entry; price None means sfAssetPrice absent (delete)."""
    return {"base": base, "quote": quote, "price": price, "scale": scale}


def series(n, price=100):
    return [entry("XRP", "Q%02d" % i, price) for i in range(n)]


def format_check(present_fields):
    for name, style in TX_FIELDS:
        if style == "soeREQUIRED" and name not in present_fields:
            return "format_rejected"
    return "format_ok"


def gate(feature_price_oracle):
    if not feature_price_oracle:
        return "temDISABLED"
    return "tesSUCCESS"


def flag_check(flags, feature_batch=True):
    if flags & UNIVERSAL_MASK:
        return "temINVALID_FLAG"
    if flags & TF_INNER_BATCH_TXN and not feature_batch:
        return "temINVALID_FLAG"
    return "tesSUCCESS"


def own_preflight(series_len, provider_len=None, uri_len=None,
                  asset_class_len=None):
    """SetOracle::preflight in source order. Length None = field absent."""
    if series_len == 0:
        return "temARRAY_EMPTY"
    if series_len > MAX_SERIES:
        return "temARRAY_TOO_LARGE"

    def invalid(length, limit):
        return length is not None and (length == 0 or length > limit)

    if (invalid(provider_len, MAX_PROVIDER)
            or invalid(uri_len, MAX_URI)
            or invalid(asset_class_len, MAX_ASSET_CLASS)):
        return "temMALFORMED"
    return "tesSUCCESS"


def preclaim(account_exists=True, close_time=CLOSE, last_update=VALID_TIME,
             existing=None, tx_entries=None, provider="prov",
             asset_class="currency", stored_provider="prov",
             stored_asset_class="currency", stored_last_update=None,
             owner_count=1, balance=10**12, reserve_base=10_000_000,
             reserve_inc=2_000_000):
    """SetOracle::preclaim in source order.

    existing is None for create, else the stored PriceData entries.
    provider/asset_class None means the tx field is absent.
    Returns (result, branch, info) where info carries the merged pair set,
    the uint32 adjustReserve value, and the reserve amount compared.
    """
    info = {"pairs": (), "adjust_reserve_u32": 0, "reserve": None}
    if not account_exists:
        return ("terNO_ACCOUNT", "no_account", info)
    if last_update < EPOCH_OFFSET:
        return ("tecINVALID_UPDATE_TIME", "below_epoch_offset", info)
    epoch = last_update - EPOCH_OFFSET
    if close_time < MAX_TIME_DELTA:
        return ("tecINTERNAL", "close_time_below_delta", info)
    if epoch < close_time - MAX_TIME_DELTA or epoch > close_time + MAX_TIME_DELTA:
        return ("tecINVALID_UPDATE_TIME", "outside_window", info)

    sle = existing is not None
    pairs = set()
    pairs_del = set()
    for e in (tx_entries if tx_entries is not None else series(1)):
        if e["base"] == e["quote"]:
            return ("temMALFORMED", "base_equals_quote", info)
        key = (e["base"], e["quote"])
        if key in pairs or key in pairs_del:
            return ("temMALFORMED", "duplicate_pair", info)
        # entry[~sfScale] > maxPriceScale: absent scale does not exceed.
        if e["scale"] is not None and e["scale"] > MAX_SCALE:
            return ("temMALFORMED", "scale_too_large", info)
        if e["price"] is not None:
            pairs.add(key)
        elif sle:
            pairs_del.add(key)
        else:
            return ("temMALFORMED", "delete_on_create", info)

    if sle:
        if stored_last_update is not None and last_update <= stored_last_update:
            return ("tecINVALID_UPDATE_TIME", "not_newer_than_stored", info)
        if ((provider is not None and provider != stored_provider)
                or (asset_class is not None
                    and asset_class != stored_asset_class)):
            return ("temMALFORMED", "inconsistent_field", info)
        for e in existing:
            key = (e["base"], e["quote"])
            if key not in pairs:
                if key in pairs_del:
                    pairs_del.discard(key)
                else:
                    pairs.add(key)
        if pairs_del:
            return ("tecTOKEN_PAIR_NOT_FOUND", "delete_unknown_pair", info)
        old_count = 2 if len(existing) > 5 else 1
        new_count = 2 if len(pairs) > 5 else 1
        # std::uint32_t adjustReserve = newCount - oldCount (wraps if -1).
        adjust = (new_count - old_count) & 0xFFFFFFFF
    else:
        if provider is None or asset_class is None:
            return ("temMALFORMED", "create_missing_field", info)
        adjust = 2 if len(pairs) > 5 else 1

    info["pairs"] = tuple(sorted(pairs))
    info["adjust_reserve_u32"] = adjust
    if not pairs:
        return ("tecARRAY_EMPTY", "merged_empty", info)
    if len(pairs) > MAX_SERIES:
        return ("tecARRAY_TOO_LARGE", "merged_too_large", info)
    # ownerCount (uint32) + adjustReserve (uint32) wraps modulo 2^32.
    reserve = reserve_base + ((owner_count + adjust) & 0xFFFFFFFF) * reserve_inc
    info["reserve"] = reserve
    if balance < reserve:
        return ("tecINSUFFICIENT_RESERVE", "insufficient_reserve", info)
    return ("tesSUCCESS", "ok", info)


def apply_create(tx_entries, uri_present=False, fix_order=True,
                 fix_keylet=True, dir_ok=True, account_present=True):
    """doApply create branch. Returns (result, effects, final_series)."""
    if fix_order:
        ordered = [tx_entries[k] for k in
                   sorted(range(len(tx_entries)),
                          key=lambda i: (tx_entries[i]["base"],
                                         tx_entries[i]["quote"]))]
    else:
        ordered = list(tx_entries)
    final = tuple((e["base"], e["quote"], e["price"], e["scale"])
                  for e in ordered)
    effects = ["set_owner"]
    if fix_keylet:
        effects.append("set_oracle_document_id")
    effects.append("set_provider")
    if uri_present:
        effects.append("set_uri")
    effects += ["set_price_data_series", "set_asset_class",
                "set_last_update_time"]
    if not dir_ok:
        return ("tecDIR_FULL", tuple(effects + ["dir_insert_attempted"]),
                final)
    effects.append("dir_insert_owner_node")
    count = 2 if len(final) > 5 else 1
    if not account_present:
        return ("tefINTERNAL", tuple(effects), final)
    effects.append("owner_count_plus_%d" % count)
    effects.append("insert_oracle")
    return ("tesSUCCESS", tuple(effects), final)


def apply_update(existing, tx_entries, uri_present=False, fix_keylet=True,
                 doc_id_present=True, account_present=True):
    """doApply update branch. Returns (result, effects, final_series).

    Stored pairs are first collected with base/quote only (price and scale
    stripped); tx entries then delete, update price/scale, or add. The
    final series is in map (sorted pair) order.
    """
    pairs = {}
    for e in existing:
        pairs[(e["base"], e["quote"])] = [e["base"], e["quote"], None, None]
    old_count = 2 if len(pairs) > 5 else 1
    for e in tx_entries:
        key = (e["base"], e["quote"])
        if e["price"] is None:
            pairs.pop(key, None)
        elif key in pairs:
            pairs[key][2] = e["price"]
            if e["scale"] is not None:
                pairs[key][3] = e["scale"]
        else:
            pairs[key] = [e["base"], e["quote"], e["price"], e["scale"]]
    final = tuple(tuple(pairs[k]) for k in sorted(pairs))
    effects = ["set_price_data_series"]
    if uri_present:
        effects.append("set_uri")
    effects.append("set_last_update_time")
    if not doc_id_present and fix_keylet:
        effects.append("backfill_oracle_document_id")
    new_count = 2 if len(pairs) > 5 else 1
    adjust = new_count - old_count
    if adjust != 0:
        if not account_present:
            return ("tefINTERNAL", tuple(effects), final)
        effects.append("owner_count_adjust_%+d" % adjust)
    effects.append("update_oracle")
    return ("tesSUCCESS", tuple(effects), final)


def apply_flow(feature=True, flags=0, feature_batch=True, **kw):
    result = gate(feature)
    if result != "tesSUCCESS":
        return (result, ())
    result = flag_check(flags, feature_batch)
    if result != "tesSUCCESS":
        return (result, ())
    result = own_preflight(kw.pop("series_len", 1),
                           kw.pop("provider_len", 4),
                           kw.pop("uri_len", None),
                           kw.pop("asset_class_len", 8))
    if result != "tesSUCCESS":
        return (result, ())
    result, _branch, _info = preclaim(**kw)
    return (result, ())


def check(case, detail, condition):
    return {"case": case, "detail": detail, "pass": bool(condition)}


def run_cases():
    cases = []
    add = cases.append
    req = {"sfOracleDocumentID", "sfLastUpdateTime", "sfPriceDataSeries"}

    # Format, feature gate, flags.
    add(check("format_required_fields_present",
              "three soeREQUIRED fields present: format ok",
              format_check(req) == "format_ok"))
    add(check("format_missing_required_rejected",
              "a required field absent: construction rejects, no TER",
              format_check(req - {"sfLastUpdateTime"}) == "format_rejected"
              and format_check(set()) == "format_rejected"))
    add(check("gate_price_oracle_off_tem_disabled",
              "featurePriceOracle off -> temDISABLED",
              gate(False) == "temDISABLED"))
    add(check("gate_off_precedes_invalid_flag",
              "gate off plus invalid flag -> temDISABLED, flag not reached",
              apply_flow(feature=False, flags=0x1)[0] == "temDISABLED"))
    add(check("flags_zero_pass_base_mask",
              "flags=0 passes the base tfUniversalMask check",
              flag_check(0) == "tesSUCCESS"))
    add(check("flags_canonical_sig_pass",
              "tfFullyCanonicalSig alone passes the base mask check",
              flag_check(TF_FULLY_CANONICAL_SIG) == "tesSUCCESS"))
    add(check("flags_inner_batch_without_batch_feature_invalid",
              "tfInnerBatchTxn with featureBatch off -> temINVALID_FLAG",
              flag_check(TF_INNER_BATCH_TXN, False) == "temINVALID_FLAG"))
    add(check("flags_low_bit_invalid",
              "flags=0x00000001 and 0xFFFFFFFF -> temINVALID_FLAG",
              flag_check(0x1) == "temINVALID_FLAG"
              and flag_check(0xFFFFFFFF) == "temINVALID_FLAG"))

    # Own preflight.
    add(check("preflight_empty_series_tem_array_empty",
              "empty sfPriceDataSeries -> temARRAY_EMPTY",
              own_preflight(0) == "temARRAY_EMPTY"))
    add(check("preflight_eleven_series_tem_array_too_large",
              "11 entries (> maxOracleDataSeries 10) -> temARRAY_TOO_LARGE",
              own_preflight(11) == "temARRAY_TOO_LARGE"))
    add(check("preflight_ten_series_passes",
              "10 entries passes the size checks",
              own_preflight(10, 4, None, 8) == "tesSUCCESS"))
    add(check("preflight_provider_empty_tem_malformed",
              "sfProvider present with length 0 -> temMALFORMED",
              own_preflight(1, 0) == "temMALFORMED"))
    add(check("preflight_provider_256_passes",
              "sfProvider length 256 (= maxOracleProvider) passes",
              own_preflight(1, 256) == "tesSUCCESS"))
    add(check("preflight_provider_257_tem_malformed",
              "sfProvider length 257 -> temMALFORMED",
              own_preflight(1, 257) == "temMALFORMED"))
    add(check("preflight_uri_257_tem_malformed",
              "sfURI length 257 (> maxOracleURI 256) -> temMALFORMED; "
              "length 0 also malformed",
              own_preflight(1, 4, 257) == "temMALFORMED"
              and own_preflight(1, 4, 0) == "temMALFORMED"))
    add(check("preflight_asset_class_17_tem_malformed",
              "sfAssetClass length 17 (> maxOracleSymbolClass 16) -> "
              "temMALFORMED",
              own_preflight(1, 4, None, 17) == "temMALFORMED"))
    add(check("preflight_asset_class_16_and_absent_optional_pass",
              "sfAssetClass length 16 passes; absent provider/URI/asset "
              "class lengths pass preflight",
              own_preflight(1, 4, None, 16) == "tesSUCCESS"
              and own_preflight(1) == "tesSUCCESS"))
    add(check("preflight_empty_series_precedes_bad_provider",
              "empty series wins over an invalid provider length",
              own_preflight(0, 0) == "temARRAY_EMPTY"
              and own_preflight(11, 0) == "temARRAY_TOO_LARGE"))

    # Preclaim: account and update-time window.
    add(check("preclaim_no_account_ter_no_account",
              "setter account entry absent -> terNO_ACCOUNT",
              preclaim(account_exists=False)[0] == "terNO_ACCOUNT"))
    add(check("preclaim_no_account_precedes_bad_time",
              "missing account wins over an invalid update time",
              preclaim(account_exists=False, last_update=0)[1]
              == "no_account"))
    add(check("preclaim_last_update_below_epoch_offset_invalid",
              "sfLastUpdateTime < epoch_offset -> tecINVALID_UPDATE_TIME",
              preclaim(last_update=EPOCH_OFFSET - 1)[1]
              == "below_epoch_offset"))
    add(check("preclaim_time_at_lower_window_edge_passes",
              "converted time exactly close-300 passes the window",
              preclaim(last_update=VALID_TIME - MAX_TIME_DELTA)[0]
              == "tesSUCCESS"))
    add(check("preclaim_time_below_lower_edge_invalid",
              "converted time close-301 -> tecINVALID_UPDATE_TIME",
              preclaim(last_update=VALID_TIME - MAX_TIME_DELTA - 1)[1]
              == "outside_window"))
    add(check("preclaim_time_at_upper_window_edge_passes",
              "converted time exactly close+300 passes the window",
              preclaim(last_update=VALID_TIME + MAX_TIME_DELTA)[0]
              == "tesSUCCESS"))
    add(check("preclaim_time_above_upper_edge_invalid",
              "converted time close+301 -> tecINVALID_UPDATE_TIME",
              preclaim(last_update=VALID_TIME + MAX_TIME_DELTA + 1)[1]
              == "outside_window"))
    add(check("preclaim_close_time_below_delta_tec_internal",
              "closeTime < 300 -> tecINTERNAL before the window compare",
              preclaim(close_time=MAX_TIME_DELTA - 1,
                       last_update=EPOCH_OFFSET)[0] == "tecINTERNAL"))

    # Preclaim: entry loop and create requirements.
    add(check("preclaim_base_equals_quote_tem_malformed",
              "sfBaseAsset == sfQuoteAsset -> temMALFORMED",
              preclaim(tx_entries=[entry("XRP", "XRP")])[1]
              == "base_equals_quote"))
    add(check("preclaim_duplicate_pair_tem_malformed",
              "same pair twice with prices -> temMALFORMED; reversed "
              "pair is a different key",
              preclaim(tx_entries=[entry("XRP", "USD"),
                                   entry("XRP", "USD")])[1]
              == "duplicate_pair"
              and preclaim(tx_entries=[entry("XRP", "USD"),
                                       entry("USD", "XRP")])[0]
              == "tesSUCCESS"))
    add(check("preclaim_duplicate_across_add_delete_tem_malformed",
              "pair in both add and delete sets -> temMALFORMED",
              preclaim(existing=series(1),
                       tx_entries=[entry("XRP", "Q00"),
                                   entry("XRP", "Q00", price=None)],
                       stored_last_update=VALID_TIME - 1)[1]
              == "duplicate_pair"))
    add(check("preclaim_scale_21_tem_malformed",
              "sfScale 21 (> maxPriceScale 20) -> temMALFORMED",
              preclaim(tx_entries=[entry("XRP", "USD", scale=21)])[1]
              == "scale_too_large"))
    add(check("preclaim_scale_20_and_absent_pass",
              "sfScale 20 passes; absent sfScale does not exceed the max",
              preclaim(tx_entries=[entry("XRP", "USD", scale=20)])[0]
              == "tesSUCCESS"
              and preclaim(tx_entries=[entry("XRP", "USD", scale=None)])[0]
              == "tesSUCCESS"))
    add(check("preclaim_delete_entry_on_create_tem_malformed",
              "entry without sfAssetPrice and no stored oracle -> "
              "temMALFORMED",
              preclaim(tx_entries=[entry("XRP", "USD", price=None)])[1]
              == "delete_on_create"))
    add(check("preclaim_create_missing_provider_tem_malformed",
              "create without sfProvider -> temMALFORMED",
              preclaim(provider=None)[1] == "create_missing_field"))
    add(check("preclaim_create_missing_asset_class_tem_malformed",
              "create without sfAssetClass -> temMALFORMED",
              preclaim(asset_class=None)[1] == "create_missing_field"))
    add(check("preclaim_create_five_pairs_reserve_one",
              "create with 5 pairs: adjustReserve 1 (band boundary)",
              preclaim(tx_entries=series(5))[2]["adjust_reserve_u32"] == 1))
    add(check("preclaim_create_six_pairs_reserve_two",
              "create with 6 pairs: adjustReserve 2",
              preclaim(tx_entries=series(6))[2]["adjust_reserve_u32"] == 2))

    # Preclaim: reserve and update merge.
    add(check("preclaim_insufficient_reserve",
              "balance below accountReserve(ownerCount+adjust) -> "
              "tecINSUFFICIENT_RESERVE",
              preclaim(balance=0)[0] == "tecINSUFFICIENT_RESERVE"))
    add(check("preclaim_balance_equal_reserve_passes",
              "balance exactly equal to the reserve passes (strict <)",
              preclaim(balance=10_000_000 + 2 * 2_000_000)[0]
              == "tesSUCCESS"))
    add(check("preclaim_update_equal_or_older_time_invalid",
              "update sfLastUpdateTime equal to or below stored -> "
              "tecINVALID_UPDATE_TIME; strictly newer passes",
              preclaim(existing=series(1),
                       stored_last_update=VALID_TIME)[1]
              == "not_newer_than_stored"
              and preclaim(existing=series(1),
                           stored_last_update=VALID_TIME + 1)[1]
              == "not_newer_than_stored"
              and preclaim(existing=series(1),
                           stored_last_update=VALID_TIME - 1)[0]
              == "tesSUCCESS"))
    add(check("preclaim_update_provider_inconsistent_tem_malformed",
              "update sfProvider differing from stored -> temMALFORMED",
              preclaim(existing=series(1), provider="other",
                       stored_last_update=VALID_TIME - 1)[1]
              == "inconsistent_field"))
    add(check("preclaim_update_asset_class_inconsistent_tem_malformed",
              "update sfAssetClass differing from stored -> temMALFORMED",
              preclaim(existing=series(1), asset_class="commodity",
                       stored_last_update=VALID_TIME - 1)[1]
              == "inconsistent_field"))
    add(check("preclaim_update_absent_fields_consistent_pass",
              "update with provider/asset class absent is consistent; "
              "matching values also pass",
              preclaim(existing=series(1), provider=None, asset_class=None,
                       stored_last_update=VALID_TIME - 1)[0] == "tesSUCCESS"
              and preclaim(existing=series(1),
                           stored_last_update=VALID_TIME - 1)[0]
              == "tesSUCCESS"))
    add(check("preclaim_update_delete_unknown_pair_not_found",
              "deleting a pair not stored -> tecTOKEN_PAIR_NOT_FOUND",
              preclaim(existing=series(1),
                       tx_entries=[entry("XRP", "ZZZ", price=None)],
                       stored_last_update=VALID_TIME - 1)[0]
              == "tecTOKEN_PAIR_NOT_FOUND"))
    add(check("preclaim_update_delete_all_tec_array_empty",
              "deleting every stored pair -> merged set empty -> "
              "tecARRAY_EMPTY",
              preclaim(existing=series(1),
                       tx_entries=[entry("XRP", "Q00", price=None)],
                       stored_last_update=VALID_TIME - 1)[0]
              == "tecARRAY_EMPTY"))
    add(check("preclaim_update_merged_over_ten_tec_array_too_large",
              "10 stored retained plus 1 new pair -> merged 11 -> "
              "tecARRAY_TOO_LARGE",
              preclaim(existing=series(10),
                       tx_entries=[entry("XRP", "NEW")],
                       stored_last_update=VALID_TIME - 1)[0]
              == "tecARRAY_TOO_LARGE"))
    add(check("preclaim_update_shrink_adjust_wraps_uint32",
              "shrink 6->5 pairs: adjustReserve is uint32 2^32-1, and "
              "ownerCount 7 + that wraps to 6 for the reserve compare",
              (lambda r: r[0] == "tesSUCCESS"
               and r[2]["adjust_reserve_u32"] == 0xFFFFFFFF
               and r[2]["reserve"] == 10_000_000 + 6 * 2_000_000)(
                  preclaim(existing=series(6),
                           tx_entries=[entry("XRP", "Q05", price=None)],
                           stored_last_update=VALID_TIME - 1,
                           owner_count=7))))
    add(check("preclaim_update_grow_and_same_band_adjust",
              "grow 5->6 pairs: adjust +1; same band 3->3: adjust 0",
              preclaim(existing=series(5),
                       tx_entries=[entry("XRP", "NEW")],
                       stored_last_update=VALID_TIME - 1,
                       owner_count=6)[2]["adjust_reserve_u32"] == 1
              and preclaim(existing=series(3),
                           tx_entries=[entry("XRP", "Q00")],
                           stored_last_update=VALID_TIME - 1,
                           owner_count=4)[2]["adjust_reserve_u32"] == 0))

    # doApply create.
    add(check("apply_create_success_effects",
              "create: owner/provider/series/asset class/time set, dir "
              "insert, owner count +1, insert, tesSUCCESS",
              apply_create(series(1), uri_present=True)[0] == "tesSUCCESS"
              and apply_create(series(1))[1][-1] == "insert_oracle"
              and "owner_count_plus_1" in apply_create(series(1))[1]))
    add(check("apply_create_dir_full_tec_dir_full",
              "dirInsert failure -> tecDIR_FULL, no insert",
              apply_create(series(1), dir_ok=False)[0] == "tecDIR_FULL"
              and "insert_oracle"
              not in apply_create(series(1), dir_ok=False)[1]))
    add(check("apply_create_adjust_fail_tef_internal",
              "owner-count adjust failure on create -> tefINTERNAL after "
              "dir insert, no insert",
              apply_create(series(1), account_present=False)[0]
              == "tefINTERNAL"
              and "insert_oracle"
              not in apply_create(series(1), account_present=False)[1]))
    add(check("apply_create_six_pairs_owner_count_plus_two",
              "create with 6 pairs: owner count +2; 5 pairs: +1",
              "owner_count_plus_2" in apply_create(series(6))[1]
              and "owner_count_plus_1" in apply_create(series(5))[1]))
    add(check("apply_create_sorted_when_fix_price_oracle_order",
              "fixPriceOracleOrder on: created series sorted by pair",
              apply_create([entry("XRP", "USD"), entry("EUR", "USD")],
                           fix_order=True)[2]
              == (("EUR", "USD", 100, 1), ("XRP", "USD", 100, 1))))
    add(check("apply_create_tx_order_without_fix",
              "fixPriceOracleOrder off: tx series copied in tx order",
              apply_create([entry("XRP", "USD"), entry("EUR", "USD")],
                           fix_order=False)[2]
              == (("XRP", "USD", 100, 1), ("EUR", "USD", 100, 1))))
    add(check("apply_create_doc_id_only_with_fix_include_keylet",
              "sfOracleDocumentID set on create only when "
              "fixIncludeKeyletFields enabled",
              "set_oracle_document_id" in apply_create(series(1))[1]
              and "set_oracle_document_id" not in
              apply_create(series(1), fix_keylet=False)[1]))

    # doApply update.
    add(check("apply_update_retained_pair_loses_price_and_scale",
              "stored pair not resubmitted is retained with neither "
              "price nor scale",
              apply_update(series(2), [entry("XRP", "Q00", price=200)])[2]
              == (("XRP", "Q00", 200, 1), ("XRP", "Q01", None, None))))
    add(check("apply_update_price_scale_and_delete",
              "resubmitted pair gets new price/scale, priceless entry "
              "deletes its pair, new pair added; absent scale strips old",
              apply_update(series(2),
                           [entry("XRP", "Q00", price=200, scale=None),
                            entry("XRP", "Q01", price=None),
                            entry("EUR", "USD", price=50, scale=2)])[2]
              == (("EUR", "USD", 50, 2), ("XRP", "Q00", 200, None))))
    add(check("apply_update_uri_time_and_doc_id_backfill",
              "URI set only if present, last update time always set, "
              "document ID backfilled only if absent and fix enabled",
              "set_uri" in apply_update(series(1), series(1),
                                        uri_present=True)[1]
              and "set_uri" not in apply_update(series(1), series(1))[1]
              and "backfill_oracle_document_id" in
              apply_update(series(1), series(1), doc_id_present=False)[1]
              and "backfill_oracle_document_id" not in
              apply_update(series(1), series(1), doc_id_present=False,
                           fix_keylet=False)[1]))
    add(check("apply_update_shrink_minus_one_and_adjust_fail",
              "shrink 6->5 pairs: owner count adjust -1; adjust failure "
              "-> tefINTERNAL with no update effect",
              "owner_count_adjust_-1" in
              apply_update(series(6),
                           [entry("XRP", "Q05", price=None)])[1]
              and apply_update(series(6),
                               [entry("XRP", "Q05", price=None)],
                               account_present=False)[0] == "tefINTERNAL"
              and "update_oracle" not in
              apply_update(series(6), [entry("XRP", "Q05", price=None)],
                           account_present=False)[1]))

    # Full flow and negative space.
    add(check("flow_gate_off_and_preflight_empty_no_effects",
              "temDISABLED and temARRAY_EMPTY propagate with no effects",
              apply_flow(feature=False) == ("temDISABLED", ())
              and apply_flow(series_len=0) == ("temARRAY_EMPTY", ())))
    create_effects = apply_create(series(1))[1]
    update_effects = apply_update(series(1), series(1))[1]
    add(check("never_deletes_oracle_or_transfers",
              "no effect deletes the oracle entry or transfers value",
              not any("delete_oracle" in e or "transfer" in e or "pay" in e
                      for e in create_effects + update_effects)))

    return cases


def main():
    results = run_cases()
    passed = sum(1 for r in results if r["pass"])
    total = len(results)
    compact = json.dumps(results, sort_keys=True, separators=(",", ":"))
    digest = hashlib.sha256(compact.encode("utf-8")).hexdigest()
    payload = {
        "pin": PIN,
        "passed": passed,
        "total": total,
        "overall_pass": passed == total,
        "digest": digest,
        "cases": results,
    }
    sys.stdout.write(json.dumps(payload, sort_keys=True, indent=2) + "\n")
    if passed == total:
        sys.stderr.write(
            "HARNESS PASS: %d/%d cases passed\n" % (passed, total))
    else:
        sys.stderr.write(
            "HARNESS FAIL: %d/%d cases passed\n" % (passed, total))
    sys.stderr.write("digest: %s\n" % digest)
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
