# Scoring Component

## Overview
The Scoring component (`src/scoring/scoring_engine.py`) manages the point-based contribution scoring system that determines how tokens are allocated to contributors.

## Core Class: ScoringEngine

### Purpose
Tracks contributor activities, calculates points based on configurable weights, and provides data for token distribution calculations.

## Key Methods

### `record_contribution()`
- **Purpose**: Records a new contribution and updates contributor points
- **Parameters**:
  - `contributor_id`: ID of the contributing user
  - `activity_type`: Type of activity (must be in scoring weights or custom_points provided)
  - `description`: Human-readable description of the contribution
  - `metadata`: Optional additional data about the contribution
  - `custom_points`: Override default points for special cases
- **Process**:
  1. Validates activity type against configured weights
  2. Calculates points (custom or from weights)
  3. Verifies contributor exists and is active
  4. Creates contribution record
  5. Updates contributor's total points

### `get_leaderboard()`
- **Purpose**: Generates ranked contributor lists for specified time periods
- **Parameters**:
  - `start_date`/`end_date`: Optional time range filter
  - `limit`: Maximum number of contributors to return
- **Returns**: List of contributors with period points, contribution count, and rank
- **Features**:
  - Aggregates points by contributor for the period
  - Orders by total points (descending)
  - Includes contribution count alongside points
  - Only includes active contributors

### `calculate_distribution_allocations()`
- **Purpose**: Calculates proportional token distribution based on earned points
- **Parameters**:
  - `total_tokens`: Total tokens available for distribution
  - `start_date`/`end_date`: Time period for calculations
  - `min_points`: Minimum points required for eligibility
- **Process**:
  1. Gets leaderboard for the period
  2. Filters contributors by minimum points
  3. Calculates tokens per point ratio
  4. Assigns tokens proportionally to each contributor
  5. Handles rounding errors by giving remainder to top contributor
- **Returns**: Complete allocation data including individual allocations and summary

### `get_period_contributions()`
- **Purpose**: Retrieves all contributions within a time period
- **Parameters**:
  - `start_date`/`end_date`: Time range
  - `activity_type`: Optional filter by activity type
- **Use Cases**: Analysis, reporting, auditing

### `get_contribution_statistics()`
- **Purpose**: Provides comprehensive analytics on contributions
- **Returns**:
  - Total contributions and points
  - Unique contributor count
  - Activity type breakdown with counts and averages
- **Features**: Supports time period filtering

## Key Features

### Flexible Activity Types
- Configurable point weights for different activity types
- Support for custom point values on individual contributions
- Validation against known activity types (unless custom points provided)

### Time-Based Analysis
- All methods support optional date range filtering
- Enables period-specific leaderboards and distributions
- Supports historical analysis and reporting

### Proportional Distribution
- Calculates fair token allocation based on contribution points
- Handles edge cases like zero points or minimum thresholds
- Manages rounding errors to ensure exact token distribution

### Comprehensive Statistics
- Activity type breakdowns with counts and averages
- Period-specific metrics
- Overall system analytics

## Data Structures

### Contribution Record
- `contributor_id`: Links to contributor
- `activity_type`: Category of contribution
- `description`: Human-readable summary
- `points`: Points awarded
- `metadata`: Additional structured data
- `created_at`: Timestamp

### Leaderboard Entry
- `contributor_id`: Contributor identifier
- `username`: Display name
- `wallet_address`: Solana wallet
- `period_points`: Points earned in period
- `contribution_count`: Number of contributions
- `rank`: Position in leaderboard

### Allocation Data
- `total_points`: Sum of all eligible points
- `total_tokens`: Tokens available for distribution
- `tokens_per_point`: Conversion ratio
- `eligible_contributors`: Number of qualifying contributors
- `allocations`: Individual contributor allocations

## Integration Points
- **Wallet Registry**: Verifies contributor existence and status
- **Distribution**: Provides allocation calculations for token distribution
- **Settings**: Uses configurable scoring weights
- **Database**: Stores contribution records and aggregates data

## Usage Examples
```python
engine = ScoringEngine()

# Record a contribution
contribution = engine.record_contribution(
    contributor_id=1,
    activity_type="code_review",
    description="Reviewed PR #123",
    metadata={"pr_number": 123}
)

# Get leaderboard for last 30 days
leaderboard = engine.get_leaderboard(
    start_date=datetime.now() - timedelta(days=30),
    limit=50
)

# Calculate token allocations
allocations = engine.calculate_distribution_allocations(
    total_tokens=1000000,
    min_points=5
)
```

## Configuration Dependencies
- `scoring_weights`: Dictionary mapping activity types to point values
- Activity types typically include: code contributions, reviews, documentation, testing, etc.