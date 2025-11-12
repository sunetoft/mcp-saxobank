# User Story 2 Testing Quick Reference

## 🚀 Quick Start
1. Restart Claude Desktop to load enhancements
2. Use these exact prompts to test

## ✅ Acceptance Scenario 1: Show Positions with P&L

**Prompt to use:**
```
Show me my current trading positions with their profit/loss
```

**What to verify:**
- ✅ Portfolio summary appears at top with total P&L
- ✅ Visual indicators: 🟢 for profitable, 🔴 for losing positions
- ✅ P&L bars showing gain/loss magnitude
- ✅ Win rate percentage displayed
- ✅ Each position shows: symbol, direction (📈Long/📉Short), P&L%, risk category

**Expected output structure:**
```
portfolio_summary:
  - status: 🟢 Profitable / 🔴 Losing
  - total_unrealized_pnl: $X,XXX.XX
  - win_rate_percentage: XX%
  - pnl_visual: 🟢🟢🟢... bar

positions:
  - 📌 position_summary: symbol, instrument
  - 📊 position_details: size, market_value, direction
  - 💰 performance: unrealized_pnl, pnl_percentage, status, pnl_visual
  - ⚠️ risk_metrics: risk_category with indicators
```

---

## ✅ Acceptance Scenario 2: Research Instruments (Tesla)

**Prompt to use:**
```
Search for Tesla stock
```

**What to verify:**
- ✅ Asset type icon appears: 📈 for Stock
- ✅ Trading status shown: ✅ Available or ⛔ Not Tradable
- ✅ All key details: UIC, symbol, exchange, currency
- ✅ Organized sections with emoji headers

**Expected output structure:**
```
instruments:
  - 🏷️ identification: 📈 TSLA, description, UIC
  - 📂 classification: Stock, NASDAQ, USD
  - ⚙️ trading_specs: tick_size, lot_size, tradable status
  - 🕐 market_info: session, timestamp
```

**Alternative searches to test:**
- `Search for Apple stock` → Should find AAPL
- `Search for MSFT` → Should find Microsoft
- `Search for EUR/USD currency pair` → Should find FX instruments

---

## ✅ Acceptance Scenario 3: Check Buying Power

**Prompt to use:**
```
Show me my account summary and buying power
```

**What to verify:**
- ✅ Buying power highlighted with status: 🟢 High / 🟡 Moderate / 🔴 Low
- ✅ Visual allocation bar: 💵 (cash) vs 📊 (securities)
- ✅ Buying power shown as percentage of portfolio
- ✅ Risk assessment with visual indicators
- ✅ Recommendations with emoji indicators: ✅ / ⚠️ / 💡

**Expected output structure:**
```
💰 account_overview:
  - total_value: $XXX,XXX
  - account_status: ✅ Active

📊 balance_breakdown:
  - cash_balance, securities_value
  - allocation_visual: 💵💵💵📊📊📊... bar

⚡ buying_power:
  - available: $XX,XXX
  - status: 🟢 High / 🟡 Moderate / 🔴 Low
  - as_percentage_of_portfolio: XX%

📈 margin_details:
  - utilization_status: 🟢/🟡/🔴 with description

🎯 risk_assessment:
  - overall_risk: 🟢/🟡/🔴 Low/Medium/High Risk
  - diversification: ⚖️ Balanced / 💵 Cash Heavy / 📊 Fully Invested
  - recommendations: list with ✅/⚠️/💡 indicators
```

---

## 🧪 Error Handling Tests

### Test 1: Invalid Input
**Prompt:** `Get quote for invalid@symbol!`

**Expected:** Helpful error with examples:
```
ValidationError: Invalid symbol format
Guidance: "Symbols must be 1-20 characters... Examples: 'AAPL', 'BRK.A'"
```

### Test 2: Not Found
**Prompt:** `Search for ZZZZZ99999`

**Expected:** Friendly "no results" with suggestions:
```
success: true
instruments: []
suggestions:
  - Try broader search term
  - Use common symbols
  - Check spelling
```

### Test 3: Missing Required Parameter
**Prompt:** `Get quote` (without symbol/UIC)

**Expected:** Clear guidance:
```
ValidationError: Either 'uic' or both 'symbol' and 'asset_type' must be provided
Guidance: Provide either UIC (e.g., 211 for AAPL) or symbol + asset_type
```

---

## 🔍 Visual Enhancements Checklist

Mark as tested:
- [ ] Portfolio summary shows at top of positions response
- [ ] P&L bars: 🟢 for gains, 🔴 for losses
- [ ] Direction indicators: 📈 Long, 📉 Short
- [ ] Buying power status: 🟢 High, 🟡 Moderate, 🔴 Low
- [ ] Allocation visual bar with 💵 and 📊
- [ ] Asset type icons: 📈 Stock, 💱 FxSpot, 🎯 Option, etc.
- [ ] Quote price movement bars: 🟩 up, 🟥 down
- [ ] Range position bar: ━━━⬤━━━
- [ ] Market sentiment: 🐂 Bullish, 🐻 Bearish, 😐 Neutral
- [ ] Risk categories with 🟢/🟡/🔴 indicators

---

## 📊 Input Validation Checklist

Test these inputs (should be validated/rejected):
- [ ] Invalid account number: `abc!@#` → Should reject
- [ ] Negative UIC: `-5` → Should reject
- [ ] Invalid symbol: `AA@PL!` → Should reject
- [ ] XSS attempt: `<script>alert(1)</script>` → Should reject and warn
- [ ] Invalid currency: `US` → Should reject (must be 3 letters)
- [ ] Out of range limit: `200` → Should reject (max 100)
- [ ] Invalid asset type: `InvalidType` → Should reject with valid list

---

## 🐛 Debugging

If something doesn't work:

1. **Check server is running:**
   ```bash
   ps aux | grep mcp_saxo
   ```

2. **Check Claude Desktop logs:**
   - Windows: `%APPDATA%\Claude\logs`
   - Look for error messages from mcp_saxo server

3. **Verify token hasn't expired:**
   - Token expires: Nov 4, 2025 12:00 UTC
   - If expired, error message should mention this

4. **Test with mock data:**
   - Config has `use_mock_data: true`
   - Should fall back gracefully if API fails

5. **Check imports:**
   ```bash
   cd /home/sunetoft/projects/mcp_saxo
   python3 test_enhancements.py
   ```

---

## ✅ Success Criteria

User Story 2 is complete when:
- [x] All 4 tools have comprehensive error handling
- [x] All formatters show visual enhancements
- [x] All inputs are validated before API calls
- [ ] All 3 acceptance scenarios work in Claude Desktop
- [ ] Error messages are helpful and actionable
- [ ] Visual indicators display correctly

---

## 📝 Notes

- Mock data is enabled by default for safe testing
- Token is valid until Nov 4, 2025 12:00 UTC (24 hours from creation)
- Account: 77775 (demo account)
- All enhancements are backward compatible
- Visual indicators may not display correctly in all terminals (use Claude Desktop UI)
