# Saxo Bank MCP Trading Server

A Model Context Protocol (MCP) server for Saxo Bank trading operations with constitutional compliance ensuring security, reliability, simplicity, and excellent user experience.

## 🚀 Quick Start (Test Mode) - Under 5 Minutes

### 1. Get a Test Token (2 minutes)
1. Go to [developer.saxo](https://www.developer.saxo/)
2. Sign up for a free developer account
3. Get a **24-hour access token** (not OAuth - just the simple token)
4. Copy the token

### 2. Setup (1 minute)
```bash
# Clone and setup
git clone <repository-url>
cd mcp_saxo

# Install dependencies
pip install -r requirements.txt

# Quick setup with token
export SAXO_ACCESS_TOKEN="your_24_hour_token_here"
python3 setup.py --test
```

### 3. Run (30 seconds)
```bash
# Start the server
python3 main.py --config config/test_mode.json --debug
```

### 4. Test (30 seconds)
```bash
# Test the integration
python3 test_e2e_integration.py
```

**🎉 Done! You now have a working Saxo Bank MCP server in test mode.**

## 🧪 Test Mode Features

- **🛡️ Safe Environment**: Uses Saxo's simulation environment
- **⚠️ Delayed Data**: 15-20 minute data delay (clearly indicated)
- **🔄 24-Hour Tokens**: Tokens expire in 24 hours (no auto-refresh)
- **🧪 Clear Indicators**: All responses show "TEST MODE"
- **🚀 Quick Setup**: No OAuth flow required

## 🔴 Live Mode Setup

⚠️ **WARNING: Live mode uses REAL MONEY for REAL TRADING**

### Prerequisites
1. Real Saxo Bank trading account
2. OAuth application credentials from developer.saxo
3. Understanding of trading risks

### Setup
```bash
# Set OAuth credentials
export SAXO_APP_KEY="your_app_key"
export SAXO_APP_SECRET="your_app_secret"

# Setup live mode
python3 setup.py --live

# Run with OAuth flow
python3 main.py --config config/live_mode.json
```

## 🛠️ Available Tools

### Core Trading Tools
- **`get_positions`**: Retrieve current trading positions with P&L
- **`get_account_summary`**: Account balance and buying power
- **`search_instruments`**: Find tradeable instruments
- **`get_quote`**: Real-time (or delayed) market quotes

### Example Usage
```json
{
  "tool": "get_positions",
  "parameters": {
    "account_key": "optional_account_filter",
    "instrument_type": "Stock"
  }
}
```

## 📋 Constitutional Compliance

This server follows strict constitutional principles:

### 🔒 Security First
- ✅ Test tokens expire in 24 hours
- ✅ Live tokens stored encrypted (AES-256)
- ✅ File permissions: 600 (owner only)
- ✅ No sensitive data in logs
- ✅ Separate test/live environments

### 🛡️ Reliability & Resilience
- ✅ Automatic retry with exponential backoff
- ✅ Graceful degradation when APIs fail
- ✅ Clear error messages with guidance
- ✅ Rate limiting prevents API abuse
- ✅ Comprehensive error handling

### 🎯 Simplicity & Maintainability
- ✅ Single-user, local-only deployment
- ✅ One tool per trading operation
- ✅ Configuration over code
- ✅ Clear separation test/live modes
- ✅ 5-minute test mode setup

### 🌟 User Experience Excellence
- ✅ Natural language tool descriptions
- ✅ Response times: <20s test, <2s live
- ✅ Helpful error messages
- ✅ Test mode clearly indicated
- ✅ Easy mode switching

## 🔧 Configuration

### Test Mode (`config/test_mode.json`)
```json
{
  "mode": "test",
  "environment": "sim",
  "authentication": {
    "type": "access_token",
    "token_expiry_hours": 24
  },
  "data_settings": {
    "data_delay_minutes": 15,
    "show_delay_warnings": true
  }
}
```

### Live Mode (`config/live_mode.json`)
```json
{
  "mode": "live",
  "environment": "production",
  "authentication": {
    "type": "oauth2",
    "auto_refresh": true,
    "token_storage": {
      "enabled": true,
      "encryption": true
    }
  }
}
```

## 🧪 Testing

### Run All Tests
```bash
# Component tests
python3 test_server.py

# MVP test for positions tool
python3 test_mvp_positions.py

# End-to-end integration
python3 test_e2e_integration.py

# Interactive test with token
python3 test_e2e_integration.py --interactive
```

### Performance Testing
```bash
# Test constitutional performance requirements
python3 -c "
import asyncio
import time
from src.tools.trading_tools import GetPositionsTool
# ... performance test code
"
```

## 📚 Architecture

```
├── src/
│   ├── auth/           # Authentication (test & OAuth)
│   ├── client/         # Saxo API client with rate limiting
│   ├── config/         # Configuration management
│   ├── formatters/     # Response formatting
│   ├── tools/          # MCP trading tools
│   └── server.py       # Main MCP server
├── config/             # Configuration files
├── main.py            # Entry point script
├── setup.py           # Quick setup script
└── test_*.py          # Test scripts
```

## 🚨 Troubleshooting

### Common Issues

#### "No SAXO_ACCESS_TOKEN found"
```bash
# Get token from developer.saxo
export SAXO_ACCESS_TOKEN="your_token_here"
```

#### "Configuration version error"
- Ensure config files use `"version": "1.0"`
- Check JSON syntax with `python3 -m json.tool config/test_mode.json`

#### "Module not found" errors
```bash
pip install -r requirements.txt
```

#### Performance issues
- Test mode: Expected <20 seconds (due to delayed data)
- Live mode: Should be <2 seconds
- Check network connectivity and token validity

### Getting Help

1. **Check logs**: Run with `--debug` flag
2. **Validate config**: `python3 setup.py --check`
3. **Test integration**: `python3 test_e2e_integration.py`
4. **Constitution compliance**: All features follow constitutional principles

## 📄 License & Compliance

- **Constitutional Compliance**: All features verified against constitutional principles
- **Security**: Test mode safe for learning, live mode requires trading account
- **Data**: Uses official Saxo Bank OpenAPI
- **Privacy**: All data stays on your local machine

## 🎯 Next Steps

1. **Start with test mode** for learning and development
2. **Get familiar** with the trading tools
3. **Test thoroughly** before considering live mode
4. **Read the constitution** for design principles
5. **Contribute** improvements following constitutional guidelines

---

**🧪 TEST MODE**: Safe learning environment with delayed data  
**🔴 LIVE MODE**: Real trading with real money - use with caution

*This server follows constitutional principles of Security, Reliability, Simplicity, and User Experience Excellence.*