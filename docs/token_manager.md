# Token Manager Component

## Overview
The Token Manager component (`src/token_manager/spl_token.py`) handles all Solana blockchain interactions for SPL token operations including creation, minting, and transfers.

## Core Class: TokenManager

### Purpose
Provides a high-level interface for SPL token operations on the Solana blockchain, abstracting away the complexity of direct blockchain interactions.

## Key Methods

### `create_token()`
- **Purpose**: Creates a new SPL token mint on Solana
- **Parameters**:
  - `decimals`: Token decimal precision (default: 9)
  - `freeze_authority`: Optional authority that can freeze token accounts
- **Process**:
  1. Generates new mint keypair
  2. Creates mint account on Solana
  3. Sets admin as mint authority
  4. Stores mint address for future operations
- **Returns**: Tuple of (PublicKey, string address)

### `mint_tokens()`
- **Purpose**: Mints new tokens to a specified wallet address
- **Parameters**:
  - `destination`: Solana wallet public key
  - `amount`: Number of tokens to mint (in base units)
- **Process**:
  1. Ensures destination has associated token account
  2. Creates mint instruction with proper decimals
  3. Adds compute unit pricing for transaction optimization
  4. Submits transaction with confirmation
- **Returns**: Transaction signature string

### `transfer_tokens()`
- **Purpose**: Transfers tokens between wallets
- **Parameters**:
  - `sender_keypair`: Sender's wallet keypair
  - `destination`: Recipient's wallet public key
  - `amount`: Tokens to transfer (in base units)
- **Process**:
  1. Gets source and destination token accounts
  2. Creates transfer instruction
  3. Signs with sender's keypair
  4. Submits transaction
- **Returns**: Transaction signature string

### `get_or_create_associated_token_account()`
- **Purpose**: Ensures a wallet has a token account for the mint
- **Parameters**: `owner`: Wallet public key
- **Process**:
  1. Calculates associated token account address
  2. Checks if account exists
  3. Creates account if needed
- **Returns**: Associated token account public key

### `get_token_balance()`
- **Purpose**: Retrieves token balance for a wallet
- **Parameters**: `wallet`: Wallet public key
- **Returns**: Token balance as integer (base units)

### `get_token_supply()`
- **Purpose**: Gets total circulating supply of the token
- **Returns**: Total supply as integer (base units)

## Key Features

### Async/Await Pattern
- All blockchain operations use async/await for non-blocking execution
- Supports concurrent operations when batching transactions
- Context manager support for proper resource cleanup

### Associated Token Accounts
- Automatic creation and management of associated token accounts
- Handles the complexity of token account derivation
- Ensures recipients can receive tokens before transfers

### Transaction Optimization
- Configurable compute unit pricing for better transaction processing
- Confirmation settings for reliable transaction execution
- Error handling for failed transactions

### Blockchain Integration
- Direct integration with Solana RPC endpoints
- Uses spl-token library for standard SPL token operations
- Supports both devnet and mainnet configurations

## Context Manager Usage
```python
async with TokenManager(admin_keypair) as token_manager:
    signature = await token_manager.mint_tokens(
        destination=recipient_wallet,
        amount=1000000  # 1 token with 6 decimals
    )
```

## Configuration Dependencies
- `solana_rpc_url`: Solana RPC endpoint URL
- `token_mint_address`: Address of the token mint (if pre-existing)
- `token_decimals`: Decimal precision for token calculations

## Security Features
- Requires admin keypair for minting operations
- Validates wallet addresses using Solana's PublicKey validation
- Proper transaction signing and confirmation
- Error handling for invalid operations

## Error Handling
- Graceful handling of network failures
- Transaction confirmation verification
- Invalid address validation
- Comprehensive error logging

## Integration Points
- **Distribution**: Called during token distribution cycles
- **Settings**: Uses configuration for RPC URLs and token parameters
- **Utils**: Leverages utility functions for keypair management

## Supported Operations
1. **Token Creation**: Deploy new SPL tokens
2. **Minting**: Create new tokens (admin only)
3. **Transfers**: Move tokens between wallets
4. **Account Management**: Create and manage token accounts
5. **Balance Queries**: Check wallet and supply balances

## Transaction Flow
1. Construct instruction(s)
2. Add compute unit pricing
3. Create and sign transaction
4. Submit to Solana network
5. Wait for confirmation
6. Return transaction signature

## Network Considerations
- Configurable compute unit pricing for network congestion
- Transaction confirmation settings for reliability
- Rate limiting considerations for batch operations
- Support for different Solana network environments