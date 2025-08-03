import json
from pathlib import Path
from typing import Union
from solders.keypair import Keypair

def load_keypair(source: Union[str, Path]) -> Keypair:
    """Load a Solana keypair from JSON file or byte array."""
    if isinstance(source, Path):
        source = str(source)
    
    # Try to load from file first
    try:
        path = Path(source)
        if path.exists() and path.is_file():
            with open(path, 'r') as f:
                data = json.load(f)
                if isinstance(data, list):
                    return Keypair.from_bytes(bytes(data))
                elif isinstance(data, dict) and 'secretKey' in data:
                    return Keypair.from_bytes(bytes(data['secretKey']))
    except Exception as e:
        raise ValueError(f"Could not load keypair from file {source}: {e}")
    
    # Try to parse as JSON array string
    try:
        data = json.loads(source)
        if isinstance(data, list):
            return Keypair.from_bytes(bytes(data))
    except:
        pass
    
    raise ValueError(f"Could not load keypair from: {source}. Expected JSON file path or JSON array string.")


def get_admin_keypair() -> Keypair:
    """Get the admin keypair from settings."""
    from ..config.settings import settings
    
    if settings.admin_keypair_path:
        return load_keypair(settings.admin_keypair_path)
    elif settings.admin_private_key:
        return load_keypair(settings.admin_private_key)
    else:
        raise ValueError(
            "No admin keypair configured. Set either ADMIN_KEYPAIR_PATH or ADMIN_PRIVATE_KEY"
        )