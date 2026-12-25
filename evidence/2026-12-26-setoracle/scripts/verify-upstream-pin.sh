#!/usr/bin/env bash
# Anchors-only check: this script verifies that the pinned upstream commit
# exists and that the source anchors cited in REPORT.md are present at that
# commit. It does not build or execute upstream code and does not verify
# behaviour beyond the presence of those anchors.
set -euo pipefail

PIN="0085a1ff885d6a446369cf73a4430f75af22be55"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT

git init -q "$WORK/repo"
git -C "$WORK/repo" remote add origin https://github.com/postfiatorg/postfiatd.git
git -C "$WORK/repo" fetch -q --depth 1 origin "$PIN"
git -C "$WORK/repo" checkout -q FETCH_HEAD

HEAD="$(git -C "$WORK/repo" rev-parse HEAD)"
if [ "$HEAD" != "$PIN" ]; then
  echo "PIN MISMATCH: HEAD=$HEAD expected=$PIN" >&2
  exit 1
fi
echo "PIN VERIFIED: $PIN"

cd "$WORK/repo"
grep -n "SetOracle::preflight" src/xrpld/app/tx/detail/SetOracle.cpp
grep -n "SetOracle::preclaim" src/xrpld/app/tx/detail/SetOracle.cpp
grep -n "SetOracle::doApply" src/xrpld/app/tx/detail/SetOracle.cpp
grep -n "temARRAY_EMPTY" src/xrpld/app/tx/detail/SetOracle.cpp
grep -n "temARRAY_TOO_LARGE" src/xrpld/app/tx/detail/SetOracle.cpp
grep -n "terNO_ACCOUNT" src/xrpld/app/tx/detail/SetOracle.cpp
grep -n "tecINVALID_UPDATE_TIME" src/xrpld/app/tx/detail/SetOracle.cpp
grep -n "tecTOKEN_PAIR_NOT_FOUND" src/xrpld/app/tx/detail/SetOracle.cpp
grep -n "tecARRAY_EMPTY" src/xrpld/app/tx/detail/SetOracle.cpp
grep -n "tecARRAY_TOO_LARGE" src/xrpld/app/tx/detail/SetOracle.cpp
grep -n "tecINSUFFICIENT_RESERVE" src/xrpld/app/tx/detail/SetOracle.cpp
grep -n "tecDIR_FULL" src/xrpld/app/tx/detail/SetOracle.cpp
grep -n "tefINTERNAL" src/xrpld/app/tx/detail/SetOracle.cpp
grep -n "ttORACLE_SET, 51" include/xrpl/protocol/detail/transactions.macro
grep -n "featurePriceOracle" include/xrpl/protocol/detail/transactions.macro
grep -n "ltORACLE, 0x0080" include/xrpl/protocol/detail/ledger_entries.macro
grep -n "maxOracleDataSeries = 10" include/xrpl/protocol/Protocol.h
grep -n "fixPriceOracleOrder" src/xrpld/app/tx/detail/SetOracle.cpp
grep -n "fixIncludeKeyletFields" src/xrpld/app/tx/detail/SetOracle.cpp

echo "UPSTREAM PIN CHECK PASS"
