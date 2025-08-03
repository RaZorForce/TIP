# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Development Commands

### Starting the Backend
```bash
cd backend
uv run main.py
```

### Testing
```bash
cd backend
uv run pytest
```

### Database Operations
```bash
# Initialize database
cd backend
uv run python -c "from src.wallet_registry.database import init_db; init_db()"

# Create SPL token (one-time setup)
cd backend
uv run python scripts/create_token.py
```

### Environment Setup
```bash
cd backend
uv sync  # Install dependencies
```

## Architecture Overview

This is a **Solana SPL Token Incentive System** with four core backend components that work together to manage contributor rewards:

### Core Components

1. **Wallet Registry** (`src/wallet_registry/`)
   - Central contributor identity management
   - Links usernames, GitHub accounts, Discord IDs to Solana wallet addresses
   - Validates all wallet addresses using Solana's Pubkey validation
   - Soft-delete pattern preserves historical data

2. **Scoring Engine** (`src/scoring/`)
   - Point-based contribution tracking system
   - Configurable activity types and point weights
   - Time-based leaderboards and analytics
   - Calculates proportional token allocation based on earned points

3. **Token Manager** (`src/token_manager/`)
   - Direct Solana blockchain interface for SPL token operations
   - Handles token creation, minting, transfers, and account management
   - Uses `solders` library (not `solana`) for keypair/pubkey operations
   - Async/await pattern for non-blocking blockchain operations

4. **Distribution** (`src/distribution/`)
   - Orchestrates automated token distribution cycles
   - Batch processing with rate limiting and error handling
   - Creates comprehensive audit trail in database
   - Supports dry-run mode for testing allocations

### Data Flow
```
Contributors register → Contributions recorded with points → Distribution calculates allocations → Tokens minted to wallets
```

### API Structure
- **FastAPI** with OpenAPI docs at `/api/v1/docs`
- **API key authentication** via `X-API-Key` header
- **Pydantic schemas** for request/response validation
- **SQLAlchemy** ORM with context managers for database operations

## Key Configuration Requirements

### Environment Variables (.env)
```env
# Required for startup
ADMIN_KEYPAIR_PATH=/path/to/keypair.json  # or ADMIN_PRIVATE_KEY
SOLANA_RPC_URL=https://api.devnet.solana.com
API_KEYS=["your-api-key"]

# Token settings
TOKEN_MINT_ADDRESS=<created-by-script>
TOKEN_DECIMALS=9
```

### Database Models Note
- **CRITICAL**: The `Contribution` model uses `extra_data` field, NOT `metadata` (SQLAlchemy reserved word)
- All imports use `solders.pubkey.Pubkey` and `solders.keypair.Keypair` (not `solana.*`)

## Development Considerations

### Import Pattern Fix Applied
The codebase has been fixed to use correct Solana imports:
- Use `from solders.pubkey import Pubkey` (not `from solana.publickey import PublicKey`)
- Use `from solders.keypair import Keypair` (not `from solana.keypair import Keypair`)

### Database Schema
- Uses SQLAlchemy with automatic table creation via `Base.metadata.create_all()`
- Contribution model uses `extra_data` instead of `metadata` to avoid SQLAlchemy conflicts
- Context managers ensure proper transaction handling

### Token Operations
- All blockchain operations are async and use context managers for resource cleanup
- Associated token accounts are automatically created for recipients
- Batch processing prevents rate limiting issues during distributions

### Error Handling
- Distribution component tracks individual transfer success/failure
- Comprehensive error logging with transaction signatures for audit trail
- Graceful degradation with partial distribution support

## API Key Authentication
All endpoints require `X-API-Key` header with valid key from settings.api_keys list.

## Testing Database
Uses SQLite by default (`./token_incentive.db`). For production, configure PostgreSQL via `DATABASE_URL`.