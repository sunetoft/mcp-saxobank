# 🚀 Using Saxo Bank MCP Server with Claude Desktop

## ✅ **Current Status: READY FOR USE!**

The Saxo Bank MCP Server is now **fully operational** and ready to use with Claude Desktop! You can query your portfolio, search instruments, get quotes, and more using natural language.

## 📋 **Quick Setup for Claude Desktop (< 5 minutes)**

### **Step 1: Verify Server Works**

Test that the server starts correctly:

```bash
cd /home/sunetoft/projects/mcp_saxo
source venv/bin/activate
python -m src.server
```

You should see logs indicating the server started successfully. Press `Ctrl+C` to stop.

### **Step 2: Configure Claude Desktop**

1. **Locate Claude Desktop config file:**
   - **Linux**: `~/.config/Claude/claude_desktop_config.json`
   - **macOS**: `~/Library/Application Support/Claude/claude_desktop_config.json`
   - **Windows**: `%APPDATA%\Claude\claude_desktop_config.json`

2. **Add the Saxo MCP Server configuration:**

```json
{
  "mcpServers": {
    "saxo-trading": {
      "command": "python3",
      "args": [
        "-m",
        "src.server"
      ],
      "cwd": "/home/sunetoft/projects/mcp_saxo",
      "env": {
        "PYTHONPATH": "/home/sunetoft/projects/mcp_saxo",
        "SAXO_CONFIG_PATH": "/home/sunetoft/projects/mcp_saxo/config.json"
      }
    }
  }
}
```

**Important**: Update the `cwd` path to match your actual project location!

### **Step 3: Restart Claude Desktop**

1. **Close Claude Desktop completely**
2. **Reopen Claude Desktop**
3. **Look for the MCP indicator** showing the saxo-trading server is connected

### **Step 4: Test with Natural Language**

Try these commands in Claude Desktop:

- 📊 **"What positions do I have?"** - View your current positions
- 💰 **"Show me my account summary"** - See account balances
- 🔍 **"Search for Apple stock"** - Find instruments  
- 💹 **"Get a quote for AAPL"** - Get current market quote
- 📈 **"What's my portfolio worth?"** - Get portfolio valuation

## 🛠️ **Available Tools**

The server provides 4 trading tools:

1. **`get_positions`** - Retrieve current trading positions with P&L
2. **`get_account_summary`** - Get account balance and buying power
3. **`search_instruments`** - Search for tradeable instruments
4. **`get_quote`** - Get real-time market quotes

## 🧪 **Test Mode Features**

Currently running in **TEST MODE** with:

- ✅ **24-hour Saxo Bank token** (from SIM environment)
- ✅ **Delayed market data** (15-20 minute delay)
- ✅ **Mock data fallback** when API unavailable
- ✅ **Full portfolio visibility**
- ⚠️ **Read-only access** (no trading in test mode)

## 💡 **What You Can Do Right Now**

### **Portfolio Management**
- ✅ View all your positions
- ✅ Check profit/loss for each position
- ✅ See total portfolio value
- ✅ Monitor account balances

### **Market Research**
- ✅ Search for any instrument by name or symbol
- ✅ Get current market quotes
- ✅ Check instrument details
- ✅ Research new investment opportunities

### **What's NOT Available (Test Mode)**
- ❌ Trading/order placement (requires live mode)
- ❌ Real-time data (15-20 min delay)
- ❌ Order history
- ❌ Trade execution

## 🔧 **Troubleshooting**

### **Server Not Connecting**

1. Check the logs in Claude Desktop (View → Developer → Toggle Developer Tools)
2. Verify the server can start manually:
   ```bash
   cd /home/sunetoft/projects/mcp_saxo
   source venv/bin/activate
   python -m src.server
   ```
3. Ensure the config path in `claude_desktop_config.json` matches your setup

### **Authentication Errors**

Your 24-hour token expires after 24 hours. To get a new one:
1. Visit https://www.developer.saxo/openapi/token
2. Generate a new 24-hour token
3. Update `config.json` with the new token
4. Update `token_created_at` and `token_expires_at` timestamps
5. Restart Claude Desktop

### **Mock Data Responses**

If you see "📋 Using mock data for development", it means:
- Token might be expired
- Network connectivity issues
- API temporarily unavailable

The system gracefully falls back to mock data so you can continue testing.

## 📊 **Example Interactions**

### **Check Portfolio**
**You**: "What's my current portfolio?"

**Claude** (using get_positions tool):
```
📊 Current Positions

📈 AAPL (Long)
   Size: 100.00
   P&L: 125.50 (+0.84%)

Total value: $15,025.00
```

### **Search for Instruments**
**You**: "Find Microsoft stock"

**Claude** (using search_instruments tool):
```
🔍 Found 1 Instrument(s)

**MSFT** - Microsoft Corporation
   Type: Stock | Currency: USD | Tradable: ✅
```

### **Get Market Quote**
**You**: "What's Tesla trading at?"

**Claude** (using get_quote tool):
```
💹 TSLA Quote (USD)

Bid: 242.50 | Ask: 242.52 | Last: 242.51
📈 Change: +2.50 (+1.04%)
Spread: 0.008% (Excellent)
```

## 🚀 **Next Steps**

### **Upgrade to Live Mode** (Future)
For real-time data and trading capabilities:
1. Complete OAuth 2.0 setup with Saxo Bank
2. Update configuration to live mode
3. Enable trading tools
4. Get automatic token refresh

### **Current Development Mode**
Perfect for:
- 🧪 Testing the MCP integration
- 📚 Learning the tool interfaces
- 🔍 Exploring portfolio data
- 🎯 Validating natural language queries

## 🎉 **You're Ready to Go!**

Your Saxo Bank MCP Server is now connected to Claude Desktop and ready to use. Try asking Claude about your portfolio, searching for instruments, or getting market quotes!

**Constitutional Compliance**: ✅
- Security: Tokens properly managed, no logging of sensitive data
- Reliability: Graceful fallback to mock data when needed
- Simplicity: Single config file, easy setup
- User Experience: Natural language interface, helpful error messages

---

**Questions or Issues?** 
- Check the logs in Claude Desktop Developer Tools
- Verify the server can start manually
- Ensure your token hasn't expired (24-hour limit)