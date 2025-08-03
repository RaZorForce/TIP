# Distribution Component

## Overview
The Distribution component (`src/distribution/distributor.py`) orchestrates the automated distribution of tokens to contributors based on their earned points during specific time periods.

## Core Class: TokenDistributor

### Purpose
Manages complete token distribution cycles, from calculating allocations to executing blockchain transactions and maintaining distribution records.

## Key Methods

### `execute_distribution()`
- **Purpose**: Main entry point for executing a distribution cycle
- **Parameters**:
  - `dry_run`: Boolean flag to test calculations without executing transactions
  - `start_date`/`end_date`: Optional date range for the distribution period
- **Process**:
  1. Calculates total tokens for the period based on settings
  2. Gets allocation data from scoring engine
  3. Creates distribution record in database
  4. Processes token transfers in batches
  5. Updates distribution status based on results

### `_process_distribution()`
- **Purpose**: Handles batch processing of individual token transfers
- **Features**:
  - Processes transfers in configurable batches (default: 5)
  - Uses asyncio for concurrent processing within batches
  - Implements delays between batches to respect rate limits
  - Tracks success/failure counts and transaction signatures

### `_send_tokens()`
- **Purpose**: Executes individual token transfers to contributors
- **Process**:
  1. Creates detailed distribution record
  2. Mints tokens to contributor's wallet
  3. Updates distribution detail with transaction signature
  4. Updates contributor's total token count
  5. Handles errors and updates status accordingly

## Key Features

### Distribution Periods
- Configurable distribution frequency (default: based on settings)
- Automatic period calculation if dates not provided
- Token allocation based on annual budget divided by distribution cycles

### Batch Processing
- Concurrent processing within batches for efficiency
- Rate limiting to avoid blockchain network issues
- Comprehensive error handling and retry logic

### Database Integration
- Creates `Distribution` records for each cycle
- Tracks individual transfers in `DistributionDetail` records
- Maintains distribution status (processing, completed, partial)
- Stores transaction signatures for audit trail

### Error Handling
- Graceful handling of failed transfers
- Partial distribution support (some transfers succeed, others fail)
- Detailed error logging and status tracking

## Distribution Statuses
- **processing**: Distribution is currently being executed
- **completed**: All transfers succeeded
- **partial**: Some transfers failed

## Integration Points
- **Scoring Engine**: Gets contribution points and calculates allocations
- **Token Manager**: Executes actual blockchain transactions
- **Wallet Registry**: Retrieves contributor wallet addresses
- **Database**: Maintains comprehensive distribution records

## Usage Example
```python
distributor = TokenDistributor()

# Dry run to preview distribution
result = await distributor.execute_distribution(dry_run=True)

# Execute actual distribution
result = await distributor.execute_distribution()
```

## Configuration Dependencies
- `distribution_frequency_days`: How often distributions occur
- `total_supply`: Total token supply for allocation calculations
- `contributor_allocation_percentage`: Percentage of supply for contributors
- `token_decimals`: Token decimal precision