# Quick Start Guide: Saxo Bank MCP Server

**Goal**: Get from zero to trading queries in under 5 minutes (test mode) or 30 minutes (live mode)

## Choose Your Mode

### 🚀 Test Mode (5 minutes)
**Best for**: Evaluation, learning, demo
- **Setup Time**: 5 minutes
- **Data**: Delayed 15-20 minutes  
- **Trading**: Read-only (no actual orders)
- **Token**: 24-hour expiry, manual renewal

### 💼 Live Mode (30 minutes, one-time)
**Best for**: Real trading, production use
- **Setup Time**: 30 minutes (one-time OAuth setup)
- **Data**: Real-time
- **Trading**: Full order execution
- **Token**: Automatic refresh, long-term use

---

## Test Mode Setup (5 Minutes)

### Step 1: Prerequisites (30 seconds)
- ✅ Python 3.9+ installed
- ✅ Claude Desktop with MCP support
- ✅ Valid Saxo Bank account (simulation or live)

### Step 2: Install MCP Server (1 minute)
```bash
# Clone and install
git clone https://github.com/yourusername/saxo-mcp-server
cd saxo-mcp-server
pip install -e .
```

### Step 3: Get 24-Hour Token (2 minutes)
1. Visit [Saxo OpenAPI Portal](https://www.developer.saxo/openapi/token)
2. Log in with your Saxo account
3. Click "Generate 24-hour Token" 
4. Copy the generated token

### Step 4: Configure Test Mode (1 minute)
```bash
# Create config directory
mkdir -p ~/.saxo

# Copy and edit config
cp config/config.test.example.json ~/.saxo/config.json

# Edit ~/.saxo/config.json and paste your token:
{
  "version": "1.0",
  "mode": "test",
  "environment": "sim",
  "test_mode": {
    "access_token": "YOUR_24_HOUR_TOKEN_HERE",
    "token_created_at": "2025-10-31T08:00:00Z",
    "token_expires_at": "2025-11-01T08:00:00Z"
  }
}
```

### Step 5: Configure Claude Desktop (30 seconds)
Edit your Claude Desktop config file:

**macOS**: `~/Library/Application Support/Claude/claude_desktop_config.json`
**Windows**: `%APPDATA%\Claude\claude_desktop_config.json`

```json
{
  "mcpServers": {
    "saxo-bank": {
      "command": "python",
      "args": ["-m", "saxo_mcp_server"],
      "env": {
        "SAXO_MODE": "test",
        "SAXO_CONFIG_PATH": "~/.saxo/config.json"
      }
    }
  }
}
```

### Step 6: Start Trading! (30 seconds)
1. Restart Claude Desktop
2. Try these commands:
   - "What positions do I have?"
   - "What's Apple trading at?"
   - "Show me my account balance"

**Expected Response Format**:
```
TEST MODE - Data delayed 15-20 minutes

Current positions:
- AAPL: 100 shares @ $178.50 (delayed price)
- MSFT: 50 shares @ $425.30 (delayed price)

⚠️ Your test token expires in 18 hours.
📌 Note: Test mode uses delayed data (15-20 min)
```

---

## Live Mode Setup (30 Minutes, One-Time)

### Step 1-2: Same as Test Mode (1.5 minutes)
Follow steps 1-2 from test mode setup above.

### Step 3: Register OAuth Application (10 minutes)
1. Visit [Saxo Developer Portal](https://www.developer.saxo/accounts/sim/developer)
2. Create new application:
   - Name: "Personal MCP Server"
   - Type: "Desktop Application"
   - Redirect URI: `http://localhost:8080/callback`
3. Save your `Client ID` and `Client Secret`

### Step 4: Configure Live Mode (2 minutes)
```bash
# Copy live mode config template
cp config/config.live.example.json ~/.saxo/config.json

# Edit ~/.saxo/config.json:
{
  "version": "1.0", 
  "mode": "live",
  "environment": "sim",
  "live_mode": {
    "client_id": "YOUR_CLIENT_ID",
    "client_secret": "YOUR_CLIENT_SECRET"
  }
}
```

### Step 5: Complete OAuth Setup (15 minutes)
```bash
# Run OAuth setup wizard
python -m saxo_mcp_server.setup_oauth

# Follow the prompts:
# 1. Browser will open to Saxo authorization page
# 2. Log in and authorize your application
# 3. You'll be redirected to localhost (this may show an error page - that's OK)
# 4. Copy the authorization code from the URL
# 5. Paste it back in the terminal
# 6. Tokens will be encrypted and stored automatically
```

### Step 6: Configure Claude Desktop (1 minute)
```json
{
  "mcpServers": {
    "saxo-bank": {
      "command": "python", 
      "args": ["-m", "saxo_mcp_server"],
      "env": {
        "SAXO_MODE": "live",
        "SAXO_CONFIG_PATH": "~/.saxo/config.json"
      }
    }
  }
}
```

### Step 7: Start Live Trading! (30 seconds)
1. Restart Claude Desktop
2. Try these commands:
   - "What positions do I have?" (real-time data)
   - "Buy 10 shares of Apple at market price" (order preview)
   - "confirm" (executes the order)

**Expected Response Format**:
```
LIVE MODE - Real-time data

Order Preview:
Buy 10 shares of AAPL at market price
Estimated price: $178.52
Estimated total: $1,785.20

⚠️ LIVE MODE - This will execute a real order with real money
Type 'confirm' to proceed or anything else to cancel
```

---

## Switching Between Modes

**From Test to Live**:
1. Edit Claude Desktop config: change `"SAXO_MODE": "test"` to `"SAXO_MODE": "live"`
2. Restart Claude Desktop
3. System automatically uses live mode configuration

**From Live to Test**:
1. Ensure you have a valid 24-hour token
2. Edit Claude Desktop config: change `"SAXO_MODE": "live"` to `"SAXO_MODE": "test"`  
3. Restart Claude Desktop
4. System automatically uses test mode configuration

**No code changes required!** Mode switching is purely configuration-driven.

---

## Common Commands to Try

### Portfolio Management
- "What positions do I currently have?"
- "What's my account balance and buying power?"
- "Show me my portfolio performance today"
- "What's the total value of my account?"

### Market Research  
- "What's Apple stock trading at right now?"
- "Search for Microsoft stock information"
- "Tell me about Tesla's current price and volume"
- "What's the bid-ask spread on Amazon?"

### Order Management (Live Mode Only)
- "Show me my pending orders"
- "Buy 50 shares of Microsoft at market price"
- "Place a limit order to buy 100 shares of Apple at $175"
- "Cancel order ORD-12345"

### History & Analysis
- "Show me my order history from last week"
- "What trades did I make yesterday?"
- "Show me my transaction history"

---

## Troubleshooting

### Test Mode Issues

**"Token expired" error**:
```bash
# Get a new 24-hour token from Saxo portal
# Update ~/.saxo/config.json with new token and timestamps
```

**"Data seems stale"**:
- Expected behavior: Test mode data is delayed 15-20 minutes  
- All responses will show delay warnings

### Live Mode Issues

**"Authentication failed"**:
```bash
# Re-run OAuth setup
python -m saxo_mcp_server.setup_oauth
```

**"Token refresh failed"**:
- Check internet connection
- Verify client credentials are correct
- May need to re-authorize application

### General Issues

**"Command not found" in Claude**:
- Verify Claude Desktop configuration is correct
- Restart Claude Desktop after config changes
- Check that MCP server is installed correctly

**"No response from server"**:
- Check Python environment and dependencies
- Verify config file path is correct
- Check file permissions on config file (should be 600)

### Getting Help

1. **Check logs**: Look in `~/.saxo/logs/saxo-mcp.log`
2. **Verify config**: Run `python -m saxo_mcp_server.check_config`
3. **Test connection**: Run `python -m saxo_mcp_server.test_connection`
4. **GitHub Issues**: Report problems at [repository issues page]

---

## What's Next?

### After Test Mode Setup
- Explore all the portfolio and market data commands
- Get familiar with the natural language interface
- When ready for live trading, follow the Live Mode setup

### After Live Mode Setup  
- Start with small test orders to verify everything works
- Set up order notifications if desired
- Explore advanced order types (limit, stop-loss)
- Consider setting up multiple accounts if needed

### Advanced Usage
- Set up custom aliases for frequent commands
- Explore batch operations for multiple instruments
- Configure custom alert thresholds
- Export data for analysis in other tools

---

## Security Reminders

- 🔒 Keep your config files secure (they contain credentials)
- 🔄 Test mode tokens expire every 24 hours
- 💰 Live mode executes real trades with real money
- 🔐 Never share your tokens or credentials
- 📁 Config files are automatically set to 600 permissions
- 🚫 Never commit credentials to version control

Ready to start trading with natural language? Choose your mode and follow the steps above!