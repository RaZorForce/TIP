# Wallet Registry Component

## Overview
The Wallet Registry component (`src/wallet_registry/service.py`) manages contributor profiles, wallet addresses, and provides comprehensive user management functionality for the token incentive program.

## Core Class: WalletRegistry

### Purpose
Serves as the central registry for all contributors, managing their identities, wallet addresses, and providing lookup and management capabilities.

## Key Methods

### `add_contributor()`
- **Purpose**: Registers a new contributor in the system
- **Parameters**:
  - `username`: Unique identifier for the contributor
  - `wallet_address`: Solana wallet address (validated)
  - `github_username`: Optional GitHub username
  - `discord_id`: Optional Discord user ID
  - `email`: Optional email address
- **Process**:
  1. Validates Solana wallet address format
  2. Creates new contributor record
  3. Sets default values (active status, zero points/tokens)
- **Returns**: Created Contributor object

### `get_contributor()`
- **Purpose**: Flexible contributor lookup by various identifiers
- **Parameters** (one required):
  - `contributor_id`: Database ID
  - `username`: System username
  - `wallet_address`: Solana wallet address
  - `github_username`: GitHub username
- **Returns**: Contributor object or None if not found
- **Use Cases**: API lookups, identity resolution, validation

### `update_contributor_wallet()`
- **Purpose**: Updates a contributor's wallet address
- **Parameters**:
  - `contributor_id`: Contributor to update
  - `new_wallet_address`: New Solana wallet (validated)
- **Process**:
  1. Validates new wallet address format
  2. Verifies contributor exists
  3. Updates wallet address and timestamp
- **Returns**: Updated Contributor object

### `list_contributors()`
- **Purpose**: Retrieves paginated list of contributors
- **Parameters**:
  - `active_only`: Filter to only active contributors (default: True)
  - `offset`: Pagination offset
  - `limit`: Maximum results to return
- **Returns**: List of Contributor objects
- **Use Cases**: Admin interfaces, reporting, bulk operations

### `get_contributors_by_points()`
- **Purpose**: Retrieves contributors ranked by total points
- **Parameters**:
  - `min_points`: Minimum points threshold
  - `limit`: Maximum results
- **Returns**: List of contributors ordered by points (descending)
- **Use Cases**: Leaderboards, high-performer identification

### `deactivate_contributor()`
- **Purpose**: Deactivates a contributor (soft delete)
- **Parameters**: `contributor_id`: Contributor to deactivate
- **Process**:
  1. Verifies contributor exists
  2. Sets is_active to False
  3. Updates timestamp
- **Returns**: Updated Contributor object
- **Note**: Preserves all historical data while preventing future activities

### `get_contributor_stats()`
- **Purpose**: Provides comprehensive statistics for a contributor
- **Parameters**: `contributor_id`: Contributor to analyze
- **Returns**: Dictionary containing:
  - Contributor profile
  - Contribution breakdown by activity type
  - Recent contributions (last 10)
  - Total points and tokens received
- **Use Cases**: Detailed contributor profiles, performance analysis

## Key Features

### Multi-Identity Support
- Links multiple identifiers (username, GitHub, Discord, email)
- Flexible lookup by any identifier
- Supports identity verification across platforms

### Wallet Address Validation
- Validates all wallet addresses using Solana's PublicKey validation
- Prevents invalid addresses from being stored
- Ensures blockchain compatibility

### Soft Delete Pattern
- Contributors are deactivated rather than deleted
- Preserves historical contribution data
- Maintains data integrity for past distributions

### Comprehensive Statistics
- Activity type breakdowns with counts and points
- Recent contribution history
- Total lifetime metrics (points, tokens)
- Performance analytics

## Data Model Integration

### Contributor Fields
- `id`: Primary key
- `username`: Unique system identifier
- `wallet_address`: Validated Solana wallet
- `github_username`: GitHub integration
- `discord_id`: Discord integration
- `email`: Contact information
- `total_points`: Lifetime points earned
- `total_tokens_received`: Lifetime tokens received
- `is_active`: Status flag
- `created_at`/`updated_at`: Timestamps

### Related Models
- **Contributions**: Links to scoring system
- **DistributionDetails**: Links to distribution records
- **Database Context**: Uses SQLAlchemy for ORM operations

## Validation and Security

### Wallet Address Validation
```python
try:
    PublicKey(wallet_address)
except:
    raise ValueError(f"Invalid Solana wallet address: {wallet_address}")
```

### Data Integrity
- Foreign key relationships maintained
- Transaction-based updates for consistency
- Proper error handling for constraint violations

## Integration Points
- **Scoring Engine**: Verifies contributor existence for contributions
- **Distribution**: Provides wallet addresses for token transfers
- **API Layer**: Serves contributor data to frontend
- **Database**: Central data storage and relationships

## Usage Examples

```python
registry = WalletRegistry()

# Register new contributor
contributor = registry.add_contributor(
    username="alice",
    wallet_address="11111111111111111111111111111112",
    github_username="alice-dev"
)

# Lookup by GitHub username
contributor = registry.get_contributor(github_username="alice-dev")

# Get detailed stats
stats = registry.get_contributor_stats(contributor.id)

# Update wallet address
updated = registry.update_contributor_wallet(
    contributor.id, 
    "22222222222222222222222222222223"
)
```

## Administrative Features
- Bulk contributor management
- Points-based ranking and filtering
- Activity monitoring and reporting
- Contributor lifecycle management

## Performance Considerations
- Indexed lookups on common identifiers
- Paginated result sets for large datasets
- Efficient joins for statistical queries
- Optimized queries for leaderboard generation