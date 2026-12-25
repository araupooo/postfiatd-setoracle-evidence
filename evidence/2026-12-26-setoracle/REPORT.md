# SetOracle — source evidence report

Pinned upstream: `postfiatorg/postfiatd` at commit `0085a1ff885d6a446369cf73a4430f75af22be55`. Every line citation
below was taken from a local checkout of that commit with `grep -n` / direct reading; no other source was used for
line numbers.

Labels: [FAKTA] is a fact read directly from the pinned source, with its citation (source-proven). [ANALISIS] is
modelled inference about how those facts compose. [ESTIMASI] is a numeric example computed from a stated rule, not a
measured value. The accompanying harness (`harness/model.py`) is synthetic: it does not execute postfiatd, builds and
links no upstream code, and observes no ledger. It mirrors branch order only. Section A8 separates what is
source-proven, what is only modelled, and what is unproven / not executed.

## A1. Format, feature gates, and flags

- [FAKTA] The transaction type is `ttORACLE_SET`, numeric type 51, handled by class `OracleSet`
  (`include/xrpl/protocol/detail/transactions.macro:664`), which is an alias for `SetOracle`
  (`src/xrpld/app/tx/detail/SetOracle.h:55`).
- [FAKTA] The macro entry marks the type `Delegation::delegatable`
  (`include/xrpl/protocol/detail/transactions.macro:665`), gates it on `featurePriceOracle`
  (`include/xrpl/protocol/detail/transactions.macro:666`), and assigns `noPriv`
  (`include/xrpl/protocol/detail/transactions.macro:667`).
- [FAKTA] The format lists three required fields, `sfOracleDocumentID`, `sfLastUpdateTime`, and
  `sfPriceDataSeries`, and three optional fields, `sfProvider`, `sfURI`, and `sfAssetClass`
  (`include/xrpl/protocol/detail/transactions.macro:669-674`).
- [FAKTA] Field types: `sfOracleDocumentID` UINT32 code 51 (`include/xrpl/protocol/detail/sfields.macro:118`),
  `sfLastUpdateTime` UINT32 code 15 (`include/xrpl/protocol/detail/sfields.macro:81`), `sfPriceDataSeries` ARRAY
  code 24 (`include/xrpl/protocol/detail/sfields.macro:441`), `sfProvider` VL code 29 and `sfAssetClass` VL code 28
  (`include/xrpl/protocol/detail/sfields.macro:318`, `include/xrpl/protocol/detail/sfields.macro:317`), `sfURI` VL
  code 5 (`include/xrpl/protocol/detail/sfields.macro:293`).
- [FAKTA] Each `sfPriceData` inner object (OBJECT code 32, `include/xrpl/protocol/detail/sfields.macro:408`) requires
  `sfBaseAsset` and `sfQuoteAsset`, optionally carries `sfAssetPrice`, and carries `sfScale` with `soeDEFAULT`
  (`src/libxrpl/protocol/InnerObjectFormats.cpp:142-150`). `sfBaseAsset`/`sfQuoteAsset` are CURRENCY codes 1/2
  (`include/xrpl/protocol/detail/sfields.macro:362-363`), `sfAssetPrice` is UINT64 code 23
  (`include/xrpl/protocol/detail/sfields.macro:161`), and `sfScale` is UINT8 code 4
  (`include/xrpl/protocol/detail/sfields.macro:39`).
- [FAKTA] Transaction construction applies the type template and may throw (`src/libxrpl/protocol/STTx.cpp:88-93`); a
  missing required field is therefore rejected before any result code exists.
- [ANALISIS] The harness labels that outcome `format_rejected`; it is a modelling label, not a TER from the source.
- [FAKTA] `featurePriceOracle` is declared `Supported::yes` with `VoteBehavior::DefaultYes`
  (`include/xrpl/protocol/detail/features.macro:77`). Two fix amendments are read inside `doApply` only:
  `fixPriceOracleOrder` (`Supported::yes`, `VoteBehavior::DefaultNo`,
  `include/xrpl/protocol/detail/features.macro:42`) and `fixIncludeKeyletFields` (`Supported::yes`,
  `VoteBehavior::DefaultNo`, `include/xrpl/protocol/detail/features.macro:38`).
- [FAKTA] Generic preflight looks up the transaction's feature and returns `temDISABLED` when that feature is not
  enabled (`src/xrpld/app/tx/detail/Transactor.h:416-420`), before the extra-features check, `preflight1`, the
  transactor's own `preflight`, and `preflight2` (`src/xrpld/app/tx/detail/Transactor.h:422-434`). A disabled feature
  therefore masks an invalid flag and any malformed series.
- [FAKTA] The transactor defines no `checkExtraFeatures` override, so the base implementation returning `true`
  applies (`src/xrpld/app/tx/detail/Transactor.h:375-379`); there is no second feature gate specific to this type.
- [FAKTA] The transactor also defines no `getFlagsMask` override (its header declares only `preflight`, `preclaim`,
  and `doApply`, `src/xrpld/app/tx/detail/SetOracle.h:45-52`), so the base mask applies: `tfUniversalMask`
  (`src/xrpld/app/tx/detail/Transactor.cpp:302-306`), where `tfUniversal` is
  `tfFullyCanonicalSig | tfInnerBatchTxn` and `tfUniversalMask` is `~tfUniversal`
  (`include/xrpl/protocol/TxFlags.h:60-63`).
- [ANALISIS] No transaction-specific flag bit is therefore permitted: the only flag bits that can pass the mask are
  the two universal bits.
- [ESTIMASI] `tfUniversal` evaluates to `0xC0000000`, so the mask evaluates to `0x3FFFFFFF`; flags `0x00000001` and
  `0xFFFFFFFF` intersect the mask, while `0x00000000` and `0x80000000` do not.
- [FAKTA] Generic `preflight0` returns `temINVALID_FLAG` when `ctx.tx.getFlags() & flagMask` is nonzero
  (`src/xrpld/app/tx/detail/Transactor.cpp:87-93`). Separately, `preflight1` returns `temINVALID_FLAG` when
  `tfInnerBatchTxn` is set but `featureBatch` is not enabled (`src/xrpld/app/tx/detail/Transactor.cpp:234-235`).
- [FAKTA] The class uses the `Normal` consequences factory (`src/xrpld/app/tx/detail/SetOracle.h:39`).
- [FAKTA] The ledger entry it creates or updates is `ltORACLE`, code `0x0080`
  (`include/xrpl/protocol/detail/ledger_entries.macro:439`), with required `sfOwner`, `sfProvider`,
  `sfPriceDataSeries`, `sfAssetClass`, `sfLastUpdateTime`, `sfOwnerNode`, `sfPreviousTxnID`, and
  `sfPreviousTxnLgrSeq`, and optional `sfOracleDocumentID` and `sfURI`
  (`include/xrpl/protocol/detail/ledger_entries.macro:440-449`).
- [FAKTA] The entry key is `keylet::oracle(account, documentID)`, hashing account and document ID under the ORACLE
  namespace into an `ltORACLE` key (`src/libxrpl/protocol/Indexes.cpp:527-532`). Identity is therefore the pair
  (account, `sfOracleDocumentID`); there is no separate owner check in this transactor.
- [FAKTA] Numeric limits: `maxOracleURI` 256 (`include/xrpl/protocol/Protocol.h:292`), `maxOracleProvider` 256
  (`include/xrpl/protocol/Protocol.h:295`), `maxOracleDataSeries` 10 (`include/xrpl/protocol/Protocol.h:298`),
  `maxOracleSymbolClass` 16 (`include/xrpl/protocol/Protocol.h:301`), `maxLastUpdateTimeDelta` 300
  (`include/xrpl/protocol/Protocol.h:306`), `maxPriceScale` 20 (`include/xrpl/protocol/Protocol.h:310`), and
  `epoch_offset` 946684800 seconds (`include/xrpl/basics/chrono.h:55-59`).

## A2. Preflight (own)

- [FAKTA] `SetOracle::preflight` first reads `sfPriceDataSeries`; an empty array returns `temARRAY_EMPTY` and a size
  above `maxOracleDataSeries` returns `temARRAY_TOO_LARGE` (`src/xrpld/app/tx/detail/SetOracle.cpp:42-46`).
- [FAKTA] It then checks the three optional VL fields: if `sfProvider`, `sfURI`, or `sfAssetClass` is present with
  length 0 or above its limit (256, 256, 16 respectively), the result is `temMALFORMED`
  (`src/xrpld/app/tx/detail/SetOracle.cpp:48-56`). Absent optional fields pass this stage.
- [FAKTA] Otherwise it returns `tesSUCCESS` (`src/xrpld/app/tx/detail/SetOracle.cpp:58`). It reads no ledger state, no
  entry contents, and neither `sfOracleDocumentID` nor `sfLastUpdateTime`.
- [ANALISIS] Ordering inside own preflight is observable only between distinct codes: empty/too-large mask a bad
  provider/URI/asset-class length. The three length checks share one code, so which field failed is not observable
  from the result.
- [ANALISIS] A priceless (delete) entry, a duplicate pair, and an excessive scale all pass preflight; they are
  preclaim matters (A3).

## A3. Preclaim: account and update-time window

- [FAKTA] Before the transactor's preclaim runs, generic dispatch performs sequence, prior-transaction/last-ledger,
  signature, fee, and permission checks, returning early on any failure
  (`src/xrpld/app/tx/detail/applySteps.cpp:196-221`).
- [ANALISIS] A generic failure therefore precedes and masks every oracle-specific outcome below; the harness models
  the flow ordering but does not reimplement those generic checks.
- [FAKTA] Step 1: the setter account entry is read; if absent, the result is `terNO_ACCOUNT`, a line the source marks
  `LCOV_EXCL_LINE` (`src/xrpld/app/tx/detail/SetOracle.cpp:64-67`). This precedes every time and entry check.
- [FAKTA] Step 2: if `sfLastUpdateTime` is below `epoch_offset`, the result is `tecINVALID_UPDATE_TIME`
  (`src/xrpld/app/tx/detail/SetOracle.cpp:75-77`). The converted value is `sfLastUpdateTime - epoch_offset`
  (`src/xrpld/app/tx/detail/SetOracle.cpp:78-79`).
- [FAKTA] Step 3: if the last closed ledger close time (in seconds) is below `maxLastUpdateTimeDelta`, the result is
  `tecINTERNAL`, also `LCOV_EXCL_LINE` (`src/xrpld/app/tx/detail/SetOracle.cpp:72-74`,
  `src/xrpld/app/tx/detail/SetOracle.cpp:80-81`).
- [FAKTA] Step 4: if the converted time is below `closeTime - 300` or above `closeTime + 300`, the result is
  `tecINVALID_UPDATE_TIME` (`src/xrpld/app/tx/detail/SetOracle.cpp:82-84`). Both window edges are inclusive: exactly
  `closeTime - 300` and exactly `closeTime + 300` pass.
- [ESTIMASI] With a model close time of 800000000, the accepted `sfLastUpdateTime` interval is
  [1746684500, 1746685100]; 1746684499 and 1746685101 both return `tecINVALID_UPDATE_TIME`, and any value below
  946684800 returns the same code by the earlier branch.

## A4. Preclaim: entry loop, create/update merge, reserve

- [FAKTA] The stored oracle entry, if any, is read by `keylet::oracle(sfAccount, sfOracleDocumentID)`
  (`src/xrpld/app/tx/detail/SetOracle.cpp:86-87`). Its presence selects update; its absence selects create.
- [FAKTA] The entry loop runs in transaction order. For each entry, in this order: `sfBaseAsset == sfQuoteAsset`
  returns `temMALFORMED` (`src/xrpld/app/tx/detail/SetOracle.cpp:94-97`); a pair key already in the add set or the
  delete set returns `temMALFORMED` (`src/xrpld/app/tx/detail/SetOracle.cpp:98-100`), where the key is the ordered
  (base, quote) currency pair (`src/xrpld/app/tx/detail/SetOracle.cpp:31-37`); a present `sfScale` above
  `maxPriceScale` returns `temMALFORMED` (`src/xrpld/app/tx/detail/SetOracle.cpp:101-102`); an entry with
  `sfAssetPrice` joins the add set, an entry without it joins the delete set only when a stored entry exists, and
  otherwise returns `temMALFORMED` (`src/xrpld/app/tx/detail/SetOracle.cpp:103-108`).
- [ANALISIS] Consequences of that order: a duplicate is reported before its scale is examined; a reversed pair
  (quote, base) is a different key and is not a duplicate; an absent `sfScale` does not exceed the maximum; a delete
  entry is malformed on create but meaningful on update. All entry-loop failures share `temMALFORMED`, so the result
  code alone does not identify which rule fired.
- [FAKTA] Update branch: `sfLastUpdateTime` must be strictly greater than the stored value, else
  `tecINVALID_UPDATE_TIME` (`src/xrpld/app/tx/detail/SetOracle.cpp:125-127`). This check runs after the entry loop,
  so a malformed entry masks a stale update time.
- [FAKTA] Update branch: a present `sfProvider` or `sfAssetClass` differing from the stored value returns
  `temMALFORMED`; an absent field is consistent (`src/xrpld/app/tx/detail/SetOracle.cpp:111-117`,
  `src/xrpld/app/tx/detail/SetOracle.cpp:129-130`). `sfURI` has no consistency check and may change freely.
- [FAKTA] Update merge: each stored pair not in the add set is either removed from the delete set (it was named for
  deletion) or added to the add set (it is retained); a delete-set remainder after this pass returns
  `tecTOKEN_PAIR_NOT_FOUND` (`src/xrpld/app/tx/detail/SetOracle.cpp:132-144`).
- [ANALISIS] Deleting a pair that is not stored is therefore the only way to reach `tecTOKEN_PAIR_NOT_FOUND`, and it
  is detected only after the consistency checks.
- [FAKTA] Create branch: absent `sfProvider` or absent `sfAssetClass` returns `temMALFORMED`
  (`src/xrpld/app/tx/detail/SetOracle.cpp:151-158`). `sfURI` remains optional on create.
- [FAKTA] After the merge, an empty pair set returns `tecARRAY_EMPTY` and a set above `maxOracleDataSeries` returns
  `tecARRAY_TOO_LARGE` (`src/xrpld/app/tx/detail/SetOracle.cpp:161-164`). Note the tec codes here versus the tem codes
  for the same conditions in preflight.
- [ANALISIS] On create the empty case is unreachable through the modelled path (preflight requires a non-empty series
  and every create entry must carry a price), while on update deleting every stored pair reaches it. The too-large
  case is reachable on update by retaining stored pairs and adding new ones beyond 10 in total, even though the
  transaction series itself passed the preflight limit.
- [FAKTA] Reserve accounting uses a band count: a pair count above 5 counts 2, otherwise 1. On create,
  `adjustReserve` is that band count (`src/xrpld/app/tx/detail/SetOracle.cpp:158`); on update it is
  `newCount - oldCount` over the same bands (`src/xrpld/app/tx/detail/SetOracle.cpp:146-149`).
- [FAKTA] `adjustReserve` is declared `std::uint32_t` (`src/xrpld/app/tx/detail/SetOracle.cpp:119`), and the reserve
  compared is `accountReserve(sfOwnerCount + adjustReserve)` against `sfBalance`, with a strict less-than returning
  `tecINSUFFICIENT_RESERVE` (`src/xrpld/app/tx/detail/SetOracle.cpp:166-171`). `accountReserve(n)` is
  `reserve + n * increment` (`include/xrpl/protocol/Fees.h:48-53`). A balance exactly equal to the reserve passes.
- [ANALISIS] On an update that shrinks across the band (6 pairs to 5), `newCount - oldCount` is -1, stored in the
  unsigned `adjustReserve` as 4294967295. The subsequent `sfOwnerCount + adjustReserve` is unsigned 32-bit arithmetic
  and wraps, so for a stored owner count that includes the old band count of 2 the sum is the owner count minus 1,
  which is the intended reserve basis. The harness models the wrap explicitly rather than treating it as a huge
  reserve.
- [ESTIMASI] Band examples: create with 5 pairs adjusts by 1, create with 6 pairs by 2; update 5 to 6 pairs adjusts
  by +1, 6 to 5 by -1 (via the wrap above), and 3 to 3 by 0. With reserve base 10000000, increment 2000000, owner
  count 7, and a 6-to-5 shrink, the compared reserve is 10000000 + 6 * 2000000 = 22000000.
- [FAKTA] Otherwise preclaim returns `tesSUCCESS` (`src/xrpld/app/tx/detail/SetOracle.cpp:173`).

## A5. Apply: create

- [FAKTA] `doApply` peeks the oracle keylet; absence selects the create branch
  (`src/xrpld/app/tx/detail/SetOracle.cpp:201`, `src/xrpld/app/tx/detail/SetOracle.cpp:214`,
  `src/xrpld/app/tx/detail/SetOracle.cpp:278-282`).
- [FAKTA] Create sets `sfOwner` from `sfAccount`, sets `sfOracleDocumentID` only when `fixIncludeKeyletFields` is
  enabled, sets `sfProvider` from the transaction, and sets `sfURI` only when present
  (`src/xrpld/app/tx/detail/SetOracle.cpp:283-290`). Preclaim has already required provider and asset class on this
  branch, so those reads are not optional here.
- [FAKTA] Series construction depends on `fixPriceOracleOrder`: without it, the transaction array is copied as-is
  (`src/xrpld/app/tx/detail/SetOracle.cpp:293-296`); with it, entries are collected into a map keyed by ordered pair
  and emitted in map order, each populated with base, quote, price, and scale when present
  (`src/xrpld/app/tx/detail/SetOracle.cpp:203-212`, `src/xrpld/app/tx/detail/SetOracle.cpp:297-309`).
- [ANALISIS] The same transaction can therefore store its series in transaction order or in sorted pair order
  depending only on that fix amendment. Duplicate pairs cannot collapse in the map because preclaim already rejected
  them.
- [FAKTA] Create then sets the series, `sfAssetClass`, and `sfLastUpdateTime`
  (`src/xrpld/app/tx/detail/SetOracle.cpp:311-313`), inserts the entry into the owner directory, and returns
  `tecDIR_FULL` (`LCOV_EXCL_LINE`) if that fails (`src/xrpld/app/tx/detail/SetOracle.cpp:315-318`). On success it
  records `sfOwnerNode` (`src/xrpld/app/tx/detail/SetOracle.cpp:320`).
- [FAKTA] The owner count is adjusted by the band count of the created series (2 above 5 pairs, else 1); failure of
  that adjustment returns `tefINTERNAL` (`LCOV_EXCL_LINE`) before the entry is inserted
  (`src/xrpld/app/tx/detail/SetOracle.cpp:322-326`). The adjustment helper returns false only when the account entry
  cannot be peeked (`src/xrpld/app/tx/detail/SetOracle.cpp:176-187`).
- [ANALISIS] On the `tecDIR_FULL` path no owner-count change and no insert have happened; on the `tefINTERNAL` path the
  directory insert has already happened but the entry insert has not. Whether those partial effects persist is a
  property of the surrounding apply machinery, which this pack does not model (A8).

## A6. Apply: update

- [FAKTA] Update first collects the stored pairs into a map, setting only base and quote on each collected object;
  price and scale are not copied (`src/xrpld/app/tx/detail/SetOracle.cpp:220-231`). The source comment states the
  intent: a pair whose price is not updated includes neither price nor scale in the updated series
  (`src/xrpld/app/tx/detail/SetOracle.cpp:216-218`).
- [ANALISIS] Every update therefore strips price and scale from any stored pair that the transaction does not
  resubmit with a price, even though preclaim counts such a pair as retained. Retention preserves the pair key, not
  its price.
- [FAKTA] Transaction entries then apply in order: a priceless entry erases its pair; a priced entry for an existing
  pair sets `sfAssetPrice` and sets `sfScale` only when present; a priced entry for a new pair is populated and added
  (`src/xrpld/app/tx/detail/SetOracle.cpp:234-257`). Because collected pairs start without scale, resubmitting a price
  without a scale also drops the previously stored scale.
- [FAKTA] The updated series is emitted in map (sorted pair) order unconditionally on this branch, with no
  `fixPriceOracleOrder` check (`src/xrpld/app/tx/detail/SetOracle.cpp:258-261`).
- [FAKTA] `sfURI` is overwritten only when present in the transaction; `sfLastUpdateTime` is always overwritten;
  `sfOracleDocumentID` is backfilled only when absent on the stored entry and `fixIncludeKeyletFields` is enabled
  (`src/xrpld/app/tx/detail/SetOracle.cpp:262-269`). Provider and asset class are never written on update.
- [FAKTA] The owner-count adjustment is the signed band difference `newCount - oldCount`; a nonzero adjustment whose
  helper fails returns `tefINTERNAL` (`LCOV_EXCL_LINE`) before `view().update(sle)`
  (`src/xrpld/app/tx/detail/SetOracle.cpp:271-276`). A zero adjustment skips the helper entirely, so a missing account
  entry cannot fail a same-band update at this step.
- [FAKTA] Both branches return `tesSUCCESS` at the end (`src/xrpld/app/tx/detail/SetOracle.cpp:329`).
- [ANALISIS] Negative space: this transactor never deletes the oracle entry itself (pair deletion is not entry
  deletion), never transfers value, never changes provider or asset class after create, and never writes
  `sfPreviousTxnID`/`sfPreviousTxnLgrSeq` itself.

## A7. Result codes and negative cases

- [FAKTA] `tesSUCCESS` is code 0 (`include/xrpl/protocol/TER.h:244`); `temMALFORMED` is -299
  (`include/xrpl/protocol/TER.h:87`); `temINVALID_FLAG` and `temDISABLED` are adjacent tem codes
  (`include/xrpl/protocol/TER.h:111-114`); `temARRAY_EMPTY` and `temARRAY_TOO_LARGE` are adjacent
  (`include/xrpl/protocol/TER.h:140-141`).
- [FAKTA] `tecDIR_FULL` is 121 (`include/xrpl/protocol/TER.h:287`), `tecINSUFFICIENT_RESERVE` is 141
  (`include/xrpl/protocol/TER.h:307`), `tecINTERNAL` is 144 (`include/xrpl/protocol/TER.h:310`),
  `tecINVALID_UPDATE_TIME` is 188, `tecTOKEN_PAIR_NOT_FOUND` is 189, `tecARRAY_EMPTY` is 190, and
  `tecARRAY_TOO_LARGE` is 191 (`include/xrpl/protocol/TER.h:354-357`). `tefINTERNAL` sits in the tef range
  (`include/xrpl/protocol/TER.h:173`) and `terNO_ACCOUNT` in the ter range (`include/xrpl/protocol/TER.h:217`).
- [ANALISIS] Complete negative-case map, in the order the checks can first fire: missing required field (construction
  rejection, no TER); feature off (`temDISABLED`); any non-universal flag bit, or inner-batch bit without
  `featureBatch` (`temINVALID_FLAG`); empty series (`temARRAY_EMPTY`); series over 10 (`temARRAY_TOO_LARGE`); bad
  provider/URI/asset-class length (`temMALFORMED`); generic preclaim failure (passthrough); missing account
  (`terNO_ACCOUNT`); update time below the epoch offset, outside the 300-second window, or not newer than stored on
  update (`tecINVALID_UPDATE_TIME`), with `tecINTERNAL` if the close time itself is below 300; base equals quote,
  duplicate pair, scale over 20, delete entry on create, inconsistent provider/asset class on update, or missing
  provider/asset class on create (all `temMALFORMED`); deleting an unstored pair (`tecTOKEN_PAIR_NOT_FOUND`); merged
  set empty (`tecARRAY_EMPTY`) or over 10 (`tecARRAY_TOO_LARGE`); balance below reserve
  (`tecINSUFFICIENT_RESERVE`); directory full on create (`tecDIR_FULL`); owner-count adjustment failure on either
  branch (`tefINTERNAL`).
- [ANALISIS] Two code families describe array size at two stages (tem in preflight for the transaction series, tec in
  preclaim for the merged set), and one code (`temMALFORMED`) covers six distinct conditions across preflight and
  preclaim; a caller seeing only the code cannot tell which condition fired.
- [FAKTA] The upstream test suite exercises headline paths including an 11-entry series giving `temARRAY_TOO_LARGE`
  and an empty series giving `temARRAY_EMPTY` (`src/test/app/Oracle_test.cpp:142-144`), stale update times giving
  `tecINVALID_UPDATE_TIME` (`src/test/app/Oracle_test.cpp:287-309`), and deleting an unknown pair giving
  `tecTOKEN_PAIR_NOT_FOUND` (`src/test/app/Oracle_test.cpp:323`, `src/test/app/Oracle_test.cpp:376`).

## A8. Limitations: proven, modelled, unproven

- Source-proven [FAKTA]: format, gates, limits, branch order, result codes, merge rules, band counts, and apply
  effects as cited above, at the single pinned commit named at the top. Behaviour at any other commit is out of
  scope.
- Modelled only [ANALISIS]/[ESTIMASI]: the harness mirrors that branch order in Python with synthetic inputs. It does
  not execute postfiatd, does not serialize transactions, and observes no ledger, so it cannot evidence consensus,
  fee, signature, sequence, delegation, or reserve behaviour beyond the arithmetic stated in the source. The
  unsigned-wrap reading of `adjustReserve`, the absent-scale reading, and all numeric examples are modelled
  interpretations of the cited code, checked for internal consistency by the harness cases, not measured on a ledger.
- Unproven / not executed: paths the source marks `LCOV_EXCL_LINE` (`terNO_ACCOUNT`, close-time `tecINTERNAL`,
  `tecDIR_FULL`, both `tefINTERNAL` returns) are modelled from the code text; no claim is made that upstream tests
  reach them. Partial-effect persistence after a failing `doApply` step, directory-page behaviour, and invariant
  enforcement are not analysed. The missing-required-field path produces no TER in the source; its harness label is a
  modelling label, flagged wherever it appears.
