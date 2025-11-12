# User Story 2: Portfolio Monitoring & Research - Test Guide

## Overview
Testing the enhanced portfolio monitoring tools with real Saxo Bank API (Account: 77775)

## Recent Changes
✅ **Fixed**: Tools now expose their parameters to Claude Desktop
✅ **Fixed**: Mock data structures match Saxo API format
✅ **Fixed**: Formatters handle both single items and Data arrays
✅ **Fixed**: Saxo API client properly passed to all tools

## Test Scenarios

### Scenario 1: View Positions with P/L
**Acceptance Criteria**: User receives formatted list with quantities, current prices, and profit/loss

**Test Commands**:
```
1. "What positions do I have?"
2. "Show me my positions"
3. "What positions do I have in my account?"
```

**Expected Results**:
- List of all open positions
- Each position shows:
  - Instrument name and symbol
  - Position size (number of shares/contracts)
  - Market value
  - Unrealized P&L (profit/loss)
  - P&L percentage
  - Direction (Long/Short)
- Summary statistics (total positions, total P&L, total exposure)
- Mock data notice if using fallback

**Parameters to Test**:
```
- "Show me my Stock positions"
- "What positions do I have for account 77775?"
- "Show me my positions including closed ones"
```

---

### Scenario 2: Research Instruments
**Acceptance Criteria**: User receives detailed instrument information including current quote and specifications

**Test Commands**:
```
1. "Tell me about Tesla stock"
2. "Search for Microsoft"
3. "Find Apple stock"  
4. "What's TSLA?"
```

**Expected Results**:
- Instrument identification (symbol, ISIN, name)
- Classification (asset type, exchange, currency, sector)
- Trading specifications (tick size, lot size, tradable status)
- Market information (trading hours, session status)
- Count of instruments found

**Parameters to Test**:
```
- "Search for stocks with 'tech' in the name"
- "Find bonds on NASDAQ"
- "Search for Apple options"
```

---

### Scenario 3: Check Buying Power
**Acceptance Criteria**: User receives available cash and purchasing power information

**Test Commands**:
```
1. "What's my buying power?"
2. "Show me my account balance"
3. "How much cash do I have available?"
4. "What's my account summary?"
```

**Expected Results**:
- Account overview (total value, currency, status)
- Balance breakdown:
  - Cash balance
  - Securities value
  - Cash percentage
  - Securities percentage
- Margin details:
  - Buying power
  - Margin available
  - Margin used
  - Utilization percentage and status
- Risk assessment:
  - Overall risk level
  - Diversification status
  - Recommendations

**Parameters to Test**:
```
- "Show me account summary for account 77775"
- "What's my buying power in USD?"
```

---

### Scenario 4: Get Real-Time Quotes
**Test Commands**:
```
1. "What's Apple trading at?"
2. "Get a quote for TSLA"
3. "What's the price of Microsoft?"
```

**Expected Results**:
- Quote summary (symbol, description, currency, quote time)
- Current prices (bid, ask, last, mid)
- Spread analysis (spread amount, percentage, quality, liquidity)
- Price movement (change amount, percentage, direction, momentum)
- Daily range (high, low, range percentage)
- Market activity (volume, activity level, sentiment)

**Parameters to Test**:
```
- "Get a quote for AAPL"
- "What's the quote for Stock with UIC 211?"
```

---

## Expected Behaviors

### ✅ Success Indicators
- Tools respond within 2-5 seconds
- Data is properly formatted and readable
- All metrics are clearly labeled
- Error messages are helpful and actionable
- Mock data notices appear when using fallback
- Parameters work correctly when specified

### ⚠️ Known Issues to Watch For
- First API call may be slower (connection setup)
- Test mode may show 15-minute delayed data warnings
- Some instruments may not be found (limited to available data)
- Empty positions list is valid if no open positions

### 🔴 Failure Indicators
- "Invalid input data for formatting" errors
- Missing or undefined values in responses
- Server crashes or disconnections
- Tools not showing parameters in Claude Desktop
- API authentication failures

---

## Testing Checklist

### Basic Functionality
- [ ] All 4 tools are visible in Claude Desktop
- [ ] Tools show their parameters/options
- [ ] Each tool responds without errors
- [ ] Responses are formatted properly
- [ ] Mock data fallback works if API fails

### Parameter Testing
- [ ] get_positions accepts account_key
- [ ] get_positions filters by instrument_type
- [ ] search_instruments accepts keywords
- [ ] search_instruments filters by asset_types
- [ ] get_quote accepts symbol parameter
- [ ] get_account_summary works with account_key

### Error Handling
- [ ] Invalid symbols show helpful errors
- [ ] Empty results are handled gracefully
- [ ] API failures fall back to mock data
- [ ] Error messages provide actionable guidance

### User Experience
- [ ] Responses are easy to read
- [ ] Important metrics are highlighted
- [ ] Summary statistics are useful
- [ ] Mode indicators are clear (TEST MODE vs LIVE MODE)

---

## Debugging

If you encounter issues:

1. **Check Claude Desktop Logs**: Look for server initialization and tool registration
2. **Verify Token**: Ensure token hasn't expired (expires Nov 3, 2025 12:24 UTC)
3. **Restart Server**: Close and reopen Claude Desktop to reload changes
4. **Check Account**: Verify account 77775 is accessible with your token

## Next Steps After Testing

Once all scenarios pass:
1. Document any issues found
2. Note improvements needed
3. Ready to enhance error messages (Task 3)
4. Ready to improve response formatting (Task 4)
