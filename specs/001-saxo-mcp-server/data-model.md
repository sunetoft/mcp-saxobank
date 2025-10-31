# Data Model: Saxo Bank MCP Server

**Feature**: Saxo Bank MCP Server  
**Date**: 2025-10-31  
**Source**: Derived from feature specification and Saxo API documentation

## Core Entities

### Account
Represents user's Saxo trading account with balances, positions, and permissions.

**Attributes**:
- `account_key: str` - Unique identifier for the account
- `account_id: str` - Human-readable account identifier
- `account_type: str` - Type of account (Normal, Cash, Margin)
- `currency: str` - Base currency of the account (USD, EUR, etc.)
- `is_margin_account: bool` - Whether margin trading is enabled
- `is_simulation: bool` - Whether this is a simulation account

**Relationships**:
- Has many Positions
- Has many Orders
- Associated with Authentication

**Validation Rules**:
- account_key must be non-empty string
- currency must be valid ISO currency code
- account_type must be from predefined list

**State Transitions**:
- Active → Suspended (account restrictions)
- Simulation ↔ Live (environment switching)

---

### Position
Individual holdings with instrument, quantity, average cost, current value, and profit/loss.

**Attributes**:
- `position_id: str` - Unique identifier for the position
- `account_key: str` - Reference to owning account
- `instrument_id: int` - Saxo instrument identifier (UIC)
- `instrument_symbol: str` - Trading symbol (AAPL, MSFT, etc.)
- `instrument_description: str` - Human-readable name
- `quantity: Decimal` - Number of shares/units held
- `average_cost: Decimal` - Average purchase price per unit
- `current_price: Decimal` - Current market price per unit
- `market_value: Decimal` - Current total value (quantity × current_price)
- `unrealized_pnl: Decimal` - Unrealized profit/loss
- `unrealized_pnl_percent: Decimal` - Unrealized P&L as percentage
- `currency: str` - Currency of the position
- `asset_type: str` - Type of instrument (Stock, Bond, FxSpot, etc.)
- `exchange: str` - Exchange where instrument is traded
- `last_updated: datetime` - Timestamp of last price update

**Relationships**:
- Belongs to Account
- References Instrument

**Validation Rules**:
- quantity must be non-zero
- average_cost must be positive
- current_price must be positive
- instrument_id must be valid Saxo UIC

**Calculations**:
```python
market_value = quantity × current_price
unrealized_pnl = market_value - (quantity × average_cost)
unrealized_pnl_percent = (unrealized_pnl / (quantity × average_cost)) × 100
```

---

### Instrument
Tradable securities with identifiers, specifications, and current market data.

**Attributes**:
- `instrument_id: int` - Saxo Universal Instrument Code (UIC)
- `symbol: str` - Trading symbol
- `description: str` - Full instrument name
- `asset_type: str` - Type (Stock, Bond, FxSpot, etc.)
- `currency: str` - Trading currency
- `exchange: str` - Primary exchange
- `exchange_id: str` - Exchange identifier
- `is_tradable: bool` - Whether instrument can be traded
- `tick_size: Decimal` - Minimum price increment
- `tick_size_scheme: str` - Tick size calculation method
- `lot_size: int` - Minimum trading unit
- `market_hours: dict` - Trading hours information
- `expiry_date: datetime` - Expiry date (for derivatives)
- `strike_price: Decimal` - Strike price (for options)
- `option_type: str` - Call or Put (for options)

**Relationships**:
- Has many Positions
- Has many Orders
- Has many Quotes

**Validation Rules**:
- instrument_id must be positive integer
- symbol must be non-empty string
- asset_type must be from Saxo's predefined list
- tick_size must be positive
- lot_size must be positive integer

**Search Capabilities**:
- By symbol (exact or partial match)
- By description (text search)
- By ISIN, CUSIP, or other identifiers
- By asset type and exchange

---

### Order
Trade requests with type (market/limit), quantity, price, status, and timestamps.

**Attributes**:
- `order_id: str` - Unique order identifier
- `account_key: str` - Reference to account
- `instrument_id: int` - Target instrument UIC
- `order_type: str` - Market, Limit, Stop, StopLimit
- `order_side: str` - Buy or Sell
- `quantity: Decimal` - Number of shares/units
- `price: Decimal` - Order price (null for market orders)
- `stop_price: Decimal` - Stop price (for stop orders)
- `time_in_force: str` - GoodTillCanceled, FillOrKill, etc.
- `status: str` - Pending, PartiallyFilled, Filled, Cancelled, Rejected
- `filled_quantity: Decimal` - Quantity executed so far
- `remaining_quantity: Decimal` - Quantity still pending
- `average_fill_price: Decimal` - Average price of executed portions
- `order_time: datetime` - When order was placed
- `last_update_time: datetime` - Last status update
- `estimated_total: Decimal` - Estimated total cost/proceeds
- `commission: Decimal` - Estimated commission
- `currency: str` - Order currency

**Relationships**:
- Belongs to Account
- References Instrument
- May have multiple Executions

**Validation Rules**:
- quantity must be positive
- price must be positive (when specified)
- order_type must be from predefined list
- order_side must be "Buy" or "Sell"
- time_in_force must be valid option

**State Transitions**:
```
Pending → PartiallyFilled → Filled
Pending → Cancelled
Pending → Rejected
PartiallyFilled → Filled
PartiallyFilled → Cancelled
```

**Business Rules**:
- Market orders cannot have price specified
- Limit orders must have price specified
- Stop orders must have stop_price specified
- remaining_quantity = quantity - filled_quantity

---

### Quote
Real-time or delayed price information with bid, ask, last trade, and data timestamp.

**Attributes**:
- `instrument_id: int` - Target instrument UIC
- `bid_price: Decimal` - Current bid price
- `bid_size: int` - Shares available at bid
- `ask_price: Decimal` - Current ask price  
- `ask_size: int` - Shares available at ask
- `last_price: Decimal` - Last traded price
- `last_size: int` - Size of last trade
- `volume: int` - Total trading volume today
- `high_price: Decimal` - Today's high price
- `low_price: Decimal` - Today's low price
- `open_price: Decimal` - Today's opening price
- `close_price: Decimal` - Previous day's closing price
- `change: Decimal` - Price change from previous close
- `change_percent: Decimal` - Percentage change
- `timestamp: datetime` - When quote was generated
- `is_delayed: bool` - Whether data is delayed
- `delay_minutes: int` - Minutes of delay (0 for real-time)
- `market_state: str` - Open, Closed, PreMarket, AfterMarket

**Relationships**:
- References Instrument

**Validation Rules**:
- bid_price ≤ ask_price (when both available)
- all prices must be positive
- sizes must be non-negative
- timestamp must be recent

**Calculations**:
```python
spread = ask_price - bid_price
spread_percent = (spread / ask_price) × 100
change = last_price - close_price
change_percent = (change / close_price) × 100
```

---

### Authentication
Mode-specific credentials (24-hour token or OAuth refresh token) with expiry tracking.

**Attributes**:
- `mode: str` - "test" or "live"
- `environment: str` - "sim" or "live"
- `access_token: str` - Current access token (encrypted in live mode)
- `refresh_token: str` - OAuth refresh token (live mode only)
- `token_created_at: datetime` - When token was issued
- `token_expires_at: datetime` - When token expires
- `client_id: str` - OAuth client ID (live mode only)
- `last_refresh_at: datetime` - Last successful token refresh
- `refresh_count: int` - Number of token refreshes

**Relationships**:
- Associated with Account

**Validation Rules**:
- mode must be "test" or "live"
- access_token must be non-empty
- token_expires_at must be in future (for valid tokens)
- refresh_token required for live mode

**Security Rules**:
- Test mode: tokens stored in plain text (24-hour expiry acceptable)
- Live mode: tokens encrypted with Fernet using derived key
- All credential files must have 600 permissions

**Behavior Differences**:

**Test Mode**:
```python
# No refresh capability
def get_access_token():
    if datetime.now() > self.token_expires_at:
        raise TokenExpiredError("24-hour token expired")
    return self.access_token
```

**Live Mode**:
```python
# Auto-refresh capability
async def get_access_token():
    if datetime.now() > (self.token_expires_at - timedelta(minutes=1)):
        await self.refresh_token()
    return self.access_token
```

## Mode-Specific Data Handling

### Test Mode Data Characteristics
- All quotes have `is_delayed: true` and `delay_minutes: 15-20`
- Token expiry warnings added to all responses
- "TEST MODE" labels on all formatted output
- Simplified authentication flow (no OAuth)

### Live Mode Data Characteristics  
- All quotes have `is_delayed: false` and `delay_minutes: 0`
- Automatic token refresh handling
- "LIVE MODE" labels on trading confirmations
- Full OAuth 2.0 authentication flow

## Data Persistence Strategy

### Configuration Data
**Storage**: JSON files in user's home directory (`~/.saxo/`)
**Format**: Structured JSON with mode-specific sections
**Security**: File permissions set to 600 (owner read/write only)

### Cache Data
**Storage**: In-memory only (no persistent cache)
**TTL**: Mode-specific time-to-live values
**Scope**: Process lifetime only (cleared on restart)

### Audit Data
**Storage**: Local log files with rotation
**Format**: JSON-structured log entries
**Content**: All trading operations with timestamps
**Retention**: User-configurable (default 90 days)

## Data Validation Framework

### Input Validation
```python
class OrderValidator:
    @staticmethod
    def validate_order_params(symbol: str, quantity: Decimal, 
                            order_type: str, price: Optional[Decimal]):
        if quantity <= 0:
            raise ValidationError("Quantity must be positive")
        if order_type == "Limit" and price is None:
            raise ValidationError("Limit orders require price")
        if order_type == "Market" and price is not None:
            raise ValidationError("Market orders cannot specify price")
```

### API Response Validation
```python
class ResponseValidator:
    @staticmethod
    def validate_position_data(data: dict):
        required_fields = ['PositionId', 'Amount', 'CurrentPrice']
        for field in required_fields:
            if field not in data:
                raise APIError(f"Missing required field: {field}")
```

## Error Handling Data Structures

### Error Response Format
```python
@dataclass
class ErrorResponse:
    error_type: str          # TokenExpiredError, ValidationError, etc.
    message: str             # User-friendly error message
    suggestion: str          # What user should do next
    mode: str               # Current operating mode
    code: str               # Machine-readable error code
    recoverable: bool       # Whether error can be automatically recovered
    details: Optional[dict] # Additional context for debugging
```

### Common Error Codes
- `TEST_TOKEN_EXPIRED`: 24-hour token needs renewal
- `LIVE_TOKEN_REFRESH_FAILED`: OAuth token refresh failed
- `INVALID_INSTRUMENT`: Symbol not found or not tradable
- `INSUFFICIENT_FUNDS`: Not enough buying power for order
- `MARKET_CLOSED`: Trading not allowed during current hours
- `RATE_LIMITED`: Too many API requests