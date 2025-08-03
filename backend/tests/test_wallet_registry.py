import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src.wallet_registry.models import Base, Contributor
from src.wallet_registry.service import WalletRegistry


@pytest.fixture
def test_db():
    """Create a test database."""
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine)
    
    yield SessionLocal()
    
    Base.metadata.drop_all(engine)


def test_add_contributor(test_db):
    """Test adding a new contributor."""
    registry = WalletRegistry()
    
    # Mock the database context
    import src.wallet_registry.database
    original_get_db_context = src.wallet_registry.database.get_db_context
    
    def mock_get_db_context():
        yield test_db
    
    src.wallet_registry.database.get_db_context = mock_get_db_context
    
    try:
        # Test valid contributor (using a valid base58 Solana address)
        contributor = registry.add_contributor(
            username="alice",
            wallet_address="7dHbWXmci3dT8UFYWYZweBLXgycu7Y3iL6trKn1Y7ARj",
            github_username="alice-dev"
        )
        
        assert contributor.username == "alice"
        assert contributor.wallet_address == "7dHbWXmci3dT8UFYWYZweBLXgycu7Y3iL6trKn1Y7ARj"
        assert contributor.github_username == "alice-dev"
        assert contributor.total_points == 0
        
    finally:
        # Restore original function
        src.wallet_registry.database.get_db_context = original_get_db_context


def test_invalid_wallet_address():
    """Test adding contributor with invalid wallet address."""
    registry = WalletRegistry()
    
    with pytest.raises(ValueError, match="Invalid Solana wallet address"):
        registry.add_contributor(
            username="bob",
            wallet_address="invalid-wallet",
            github_username="bob-dev"
        )