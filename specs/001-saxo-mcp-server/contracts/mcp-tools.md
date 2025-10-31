# MCP Tools Contract: Saxo Bank MCP Server

**Version**: 1.0  
**Date**: 2025-10-31  
**Protocol**: Model Context Protocol (MCP)  
**Transport**: stdio (JSON-RPC)

## Tool Definitions

### Portfolio Management Tools

#### get_positions
**Description**: Retrieve all current positions in the account
**Category**: Portfolio
**Mode Support**: Both test and live

**Arguments**:
```json
{
  "account_key": {
    "type": "string",
    "description": "Account identifier (optional, uses default if not provided)",
    "required": false
  }
}
```

**Response Format**:
```json
{
  "mode": "test|live",
  "timestamp": "2025-10-31T12:00:00Z",
  "data_delay_minutes": 0,
  "positions": [
    {
      "position_id": "12345",
      "instrument_symbol": "AAPL",
      "instrument_description": "Apple Inc",
      "quantity": 100,
      "average_cost": 175.50,
      "current_price": 178.72,
      "market_value": 17872.00,
      "unrealized_pnl": 322.00,
      "unrealized_pnl_percent": 1.83,
      "currency": "USD",
      "asset_type": "Stock",
      "exchange": "NASDAQ"
    }
  ],
  "total_market_value": 50000.00,
  "total_unrealized_pnl": 1250.00,
  "warnings": ["TEST MODE - Data delayed 15-20 minutes"]
}
```

**Error Scenarios**:
- Invalid account_key: Return account not found error
- Expired token (test mode): Return token expiry error with renewal instructions
- API unavailable: Return service unavailable with retry suggestion

---

#### get_account_summary
**Description**: Get account balances and buying power information
**Category**: Portfolio
**Mode Support**: Both test and live

**Arguments**:
```json
{
  "account_key": {
    "type": "string", 
    "description": "Account identifier (optional)",
    "required": false
  }
}
```

**Response Format**:
```json
{
  "mode": "test|live",
  "timestamp": "2025-10-31T12:00:00Z",
  "account_key": "ABC123",
  "account_id": "12345678",
  "currency": "USD",
  "cash_balance": 25000.00,
  "total_value": 75000.00,
  "buying_power": 50000.00,
  "margin_utilization": 0.25,
  "is_margin_account": true,
  "warnings": []
}
```

---

### Market Data Tools

#### search_instruments
**Description**: Search for tradable instruments by symbol, name, or identifier
**Category**: Market Data
**Mode Support**: Both test and live

**Arguments**:
```json
{
  "query": {
    "type": "string",
    "description": "Search term (symbol, company name, or identifier)",
    "required": true
  },
  "asset_types": {
    "type": "array",
    "description": "Filter by asset types (Stock, Bond, FxSpot, etc.)",
    "items": {"type": "string"},
    "required": false
  },
  "limit": {
    "type": "integer",
    "description": "Maximum number of results (default 10, max 50)",
    "required": false,
    "default": 10
  }
}
```

**Response Format**:
```json
{
  "mode": "test|live",
  "query": "AAPL",
  "results": [
    {
      "instrument_id": 211,
      "symbol": "AAPL",
      "description": "Apple Inc",
      "asset_type": "Stock",
      "currency": "USD",
      "exchange": "NASDAQ",
      "is_tradable": true,
      "lot_size": 1,
      "tick_size": 0.01
    }
  ],
  "total_results": 1,
  "warnings": ["TEST MODE - Data delayed 15-20 minutes"]
}
```

---

#### get_quote
**Description**: Get current price quote for an instrument
**Category**: Market Data
**Mode Support**: Both test and live

**Arguments**:
```json
{
  "symbol": {
    "type": "string",
    "description": "Instrument symbol (e.g., AAPL, MSFT)",
    "required": false
  },
  "instrument_id": {
    "type": "integer", 
    "description": "Saxo instrument ID (UIC)",
    "required": false
  }
}
```
*Note: Either symbol or instrument_id must be provided*

**Response Format**:
```json
{
  "mode": "test|live",
  "timestamp": "2025-10-31T12:00:00Z",
  "is_delayed": false,
  "delay_minutes": 0,
  "instrument": {
    "instrument_id": 211,
    "symbol": "AAPL",
    "description": "Apple Inc"
  },
  "quote": {
    "bid_price": 178.50,
    "bid_size": 200,
    "ask_price": 178.55,
    "ask_size": 300,
    "last_price": 178.52,
    "last_size": 100,
    "volume": 45000000,
    "high_price": 179.25,
    "low_price": 177.80,
    "open_price": 178.00,
    "close_price": 177.90,
    "change": 0.62,
    "change_percent": 0.35,
    "market_state": "Open"
  },
  "warnings": []
}
```

---

### Trading Tools

#### preview_order
**Description**: Preview order details before execution (dry run)
**Category**: Trading
**Mode Support**: Both test and live

**Arguments**:
```json
{
  "symbol": {
    "type": "string",
    "description": "Instrument symbol",
    "required": true
  },
  "order_side": {
    "type": "string", 
    "description": "Buy or Sell",
    "enum": ["Buy", "Sell"],
    "required": true
  },
  "quantity": {
    "type": "number",
    "description": "Number of shares/units",
    "required": true
  },
  "order_type": {
    "type": "string",
    "description": "Order type",
    "enum": ["Market", "Limit", "Stop", "StopLimit"],
    "required": true
  },
  "price": {
    "type": "number",
    "description": "Order price (required for Limit orders)",
    "required": false
  },
  "account_key": {
    "type": "string",
    "description": "Account identifier (optional)",
    "required": false
  }
}
```

**Response Format**:
```json
{
  "mode": "live",
  "preview": {
    "instrument": {
      "symbol": "AAPL",
      "description": "Apple Inc",
      "current_price": 178.52
    },
    "order": {
      "side": "Buy",
      "quantity": 100,
      "order_type": "Market",
      "estimated_price": 178.55,
      "estimated_total": 17855.00,
      "estimated_commission": 1.00
    },
    "account_impact": {
      "required_cash": 17856.00,
      "available_cash": 25000.00,
      "remaining_cash": 7144.00
    }
  },
  "validation": {
    "is_valid": true,
    "errors": [],
    "warnings": ["Market order may execute at different price"]
  },
  "confirmation_required": "Type 'confirm' to execute this order"
}
```

---

#### place_order
**Description**: Execute a trading order
**Category**: Trading
**Mode Support**: Live mode only (test mode returns error)

**Arguments**:
```json
{
  "symbol": {
    "type": "string",
    "description": "Instrument symbol", 
    "required": true
  },
  "order_side": {
    "type": "string",
    "description": "Buy or Sell",
    "enum": ["Buy", "Sell"],
    "required": true
  },
  "quantity": {
    "type": "number",
    "description": "Number of shares/units",
    "required": true
  },
  "order_type": {
    "type": "string",
    "description": "Order type",
    "enum": ["Market", "Limit", "Stop", "StopLimit"],
    "required": true
  },
  "price": {
    "type": "number", 
    "description": "Order price (required for Limit orders)",
    "required": false
  },
  "confirmation": {
    "type": "string",
    "description": "Must be 'confirm' to execute order",
    "required": true
  },
  "account_key": {
    "type": "string",
    "description": "Account identifier (optional)",
    "required": false
  }
}
```

**Response Format**:
```json
{
  "mode": "live",
  "order_result": {
    "order_id": "ORD-789012",
    "status": "Pending",
    "message": "Order placed successfully",
    "instrument": {
      "symbol": "AAPL",
      "description": "Apple Inc"
    },
    "order_details": {
      "side": "Buy",
      "quantity": 100,
      "order_type": "Market",
      "time_in_force": "GoodTillCanceled",
      "estimated_total": 17855.00
    },
    "timestamps": {
      "order_time": "2025-10-31T12:05:30Z"
    }
  },
  "warnings": ["LIVE MODE - Real money order executed"]
}
```

**Test Mode Response**:
```json
{
  "mode": "test",
  "error": {
    "type": "ModeRestrictionError",
    "message": "Order execution not available in test mode",
    "suggestion": "Switch to live mode to execute real orders",
    "code": "TEST_MODE_RESTRICTION"
  }
}
```

---

#### get_orders
**Description**: Get pending and recent orders
**Category**: Trading  
**Mode Support**: Both test and live

**Arguments**:
```json
{
  "status": {
    "type": "string",
    "description": "Filter by order status",
    "enum": ["Pending", "Filled", "Cancelled", "All"],
    "required": false,
    "default": "Pending"
  },
  "limit": {
    "type": "integer",
    "description": "Maximum number of orders to return",
    "required": false,
    "default": 20
  },
  "account_key": {
    "type": "string",
    "description": "Account identifier (optional)",
    "required": false
  }
}
```

**Response Format**:
```json
{
  "mode": "live",
  "orders": [
    {
      "order_id": "ORD-789012",
      "instrument": {
        "symbol": "AAPL",
        "description": "Apple Inc"
      },
      "order_side": "Buy",
      "quantity": 100,
      "order_type": "Limit",
      "price": 175.00,
      "status": "Pending",
      "filled_quantity": 0,
      "remaining_quantity": 100,
      "order_time": "2025-10-31T12:05:30Z",
      "time_in_force": "GoodTillCanceled"
    }
  ],
  "total_orders": 1,
  "warnings": []
}
```

---

#### cancel_order
**Description**: Cancel a pending order
**Category**: Trading
**Mode Support**: Both test and live

**Arguments**:
```json
{
  "order_id": {
    "type": "string",
    "description": "Order identifier to cancel",
    "required": true
  },
  "account_key": {
    "type": "string",
    "description": "Account identifier (optional)", 
    "required": false
  }
}
```

**Response Format**:
```json
{
  "mode": "live",
  "cancellation_result": {
    "order_id": "ORD-789012",
    "status": "Cancelled",
    "message": "Order cancelled successfully",
    "cancelled_at": "2025-10-31T12:10:00Z"
  },
  "warnings": []
}
```

---

### History Tools

#### get_order_history
**Description**: Get historical order information
**Category**: History
**Mode Support**: Both test and live

**Arguments**:
```json
{
  "days": {
    "type": "integer",
    "description": "Number of days back to retrieve (max 90)",
    "required": false,
    "default": 7
  },
  "status": {
    "type": "string",
    "description": "Filter by order status",
    "enum": ["Filled", "Cancelled", "All"],
    "required": false,
    "default": "All"
  },
  "account_key": {
    "type": "string",
    "description": "Account identifier (optional)",
    "required": false
  }
}
```

**Response Format**:
```json
{
  "mode": "live",
  "period": "Last 7 days",
  "orders": [
    {
      "order_id": "ORD-789011",
      "instrument": {
        "symbol": "MSFT",
        "description": "Microsoft Corp"
      },
      "order_side": "Buy",
      "quantity": 50,
      "order_type": "Market",
      "status": "Filled",
      "filled_quantity": 50,
      "average_fill_price": 425.30,
      "total_amount": 21265.00,
      "commission": 1.00,
      "order_time": "2025-10-30T14:30:00Z",
      "fill_time": "2025-10-30T14:30:15Z"
    }
  ],
  "summary": {
    "total_orders": 5,
    "filled_orders": 4,
    "cancelled_orders": 1,
    "total_volume": 125000.00
  },
  "warnings": []
}
```

## Error Response Format

All tools return errors in this standardized format:

```json
{
  "error": {
    "type": "ErrorType",
    "message": "Human-readable error description",
    "suggestion": "What the user should do next",
    "mode": "test|live",
    "code": "MACHINE_READABLE_CODE",
    "recoverable": true,
    "details": {
      "additional_context": "value"
    }
  }
}
```

## Common Error Codes

- `TEST_TOKEN_EXPIRED`: 24-hour test token has expired
- `LIVE_TOKEN_REFRESH_FAILED`: OAuth token refresh failed
- `INVALID_INSTRUMENT`: Symbol not found or not tradable
- `INSUFFICIENT_FUNDS`: Not enough buying power for order
- `INVALID_ORDER_PARAMS`: Order parameters validation failed
- `MARKET_CLOSED`: Trading not allowed during current hours
- `RATE_LIMITED`: Too many API requests
- `API_UNAVAILABLE`: Saxo API temporarily unavailable
- `NETWORK_ERROR`: Network connectivity issues
- `MODE_RESTRICTION`: Operation not allowed in current mode

## Mode-Specific Behavior

### Test Mode Characteristics
- All responses include `"mode": "test"`
- Market data includes `"is_delayed": true` and `"delay_minutes": 15-20`
- Warning messages include delay notifications
- Token expiry warnings added when < 2 hours remaining
- Order execution tools return mode restriction errors
- All responses labeled with "TEST MODE" indicators

### Live Mode Characteristics  
- All responses include `"mode": "live"`
- Market data includes `"is_delayed": false` and `"delay_minutes": 0`
- Automatic token refresh handled transparently
- Full trading functionality available
- Trading confirmations include "LIVE MODE" warnings
- Real money operations require explicit confirmation

## Rate Limiting

- Maximum 100 requests per minute per tool category
- Burst allowance of 20 requests
- Rate limit headers included in responses:
  ```json
  {
    "rate_limit": {
      "remaining": 95,
      "reset_time": "2025-10-31T12:01:00Z",
      "limit": 100
    }
  }
  ```

## Authentication Requirements

### Test Mode
- Valid 24-hour access token required
- Token must not be expired
- Warnings provided when token expires in < 2 hours

### Live Mode  
- Valid OAuth access token required
- Automatic refresh attempted when token expires in < 1 minute
- Re-authorization required if refresh fails

## Data Freshness

### Test Mode
- All data delayed 15-20 minutes (Saxo limitation)
- Timestamps show actual data age
- Clear delay indicators in all responses

### Live Mode
- Real-time data for quotes and market information
- Position and account data refreshed on each request
- No artificial delays introduced